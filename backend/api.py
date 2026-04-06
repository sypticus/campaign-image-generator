import base64
import logging
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

import storage
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from image_gen import GEN_MODEL, ImageGen, LANDSCAPE, PORTRAIT
from models import Brief, DefaultImage, LocalizedImage, Product
from pydantic import ValidationError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

#Confirm OPEN_AI key
if not os.environ.get("OPENAI_API_KEY"):
    raise RuntimeError(
        "OPENAI_API_KEY environment variable is not set. "
        "Copy .env.example to .env and add your key."
    )


# Setup paths
FRONTEND_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "frontend"
)

SHARED_DIR = "/shared"
os.makedirs(SHARED_DIR, exist_ok=True)

IMAGES_DIR = os.path.join(os.path.dirname(SHARED_DIR), "images")
os.makedirs(IMAGES_DIR, exist_ok=True)


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}



image_gen = ImageGen(images_dir=IMAGES_DIR)


# Serialises all file read-modify-write operations that occur from worker threads.
#TODO: This should be better
_file_lock = threading.Lock()

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


app = Flask(__name__)
CORS(app)


# ── Shared helpers ─────────────────────────────────────────────────────────


def resolve_product_image(product: dict, images: dict | None = None) -> dict:
    """Resolve the default_image UUID to the full image object.

    Args:
        product: Raw product dict from storage.
        images: Pre-loaded images dict. If None, images.json is loaded on demand.
                Pass a pre-loaded dict when resolving many products to avoid
                reading the file repeatedly.
    """
    product = dict(product)
    if product.get("default_image"):
        if images is None:
            images = storage.load_images()
        product["default_image"] = images.get(str(product["default_image"]))
    return product


def format_validation_error(e: ValidationError) -> str:
    """Return a human-readable message for the first Pydantic validation error."""
    first = e.errors()[0]
    loc = " -> ".join(str(part) for part in first["loc"]) if first["loc"] else "input"
    return f"{loc}: {first['msg']}" if loc != "input" else first["msg"]


# ── Product endpoints ──────────────────────────────────────────────────────

#Import products
@app.route("/products", methods=["POST"])
def import_products():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    products = []
    image_map = {}  # product_id -> base64 string

    try:
        for product_data in data:
            b64 = product_data.pop("default_image_b64", None)
            product = Product.model_validate(product_data)
            products.append(product)
            if b64:
                # Strip data URL prefix if present (e.g. "data:image/png;base64,...")
                if isinstance(b64, str) and b64.startswith("data:"):
                    b64 = b64.split(",", 1)[1]
                image_map[product.id] = b64
    except ValidationError as e:
        return jsonify({"error": format_validation_error(e)}), 400

    storage.save_products(products)

    for product_id, b64 in image_map.items():
        try:
            _save_generated_image(product_id, b64)
        except Exception as e:
            logger.warning("Failed to save image for product '%s': %s", product_id, e)

    # Load images once and resolve for all returned products.
    images = storage.load_images()
    return jsonify(
        [resolve_product_image(p.model_dump(mode="json"), images) for p in products]
    ), 201


@app.route("/products", methods=["GET"])
def get_products():
    products = storage.load_products()
    images = storage.load_images()
    return jsonify([resolve_product_image(p, images) for p in products.values()])


@app.route("/products/<product_id>", methods=["GET"])
def get_product(product_id):
    products = storage.load_products()
    if product_id not in products:
        return jsonify({"error": f"Product '{product_id}' not found"}), 404
    return jsonify(resolve_product_image(products[product_id]))


@app.route("/products/<product_id>/default_image", methods=["POST"])
def set_default_image(product_id):
    products = storage.load_products()
    if product_id not in products:
        return jsonify({"error": f"Product '{product_id}' not found"}), 404

    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify(
            {
                "error": f"File type not allowed. Supported types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            }
        ), 400

    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4()}.{ext}"
    file.save(os.path.join(IMAGES_DIR, filename))

    try:
        image = DefaultImage.model_validate({"image_link": f"/images/{filename}"})
    except ValidationError as e:
        return jsonify({"error": format_validation_error(e)}), 400

    storage.save_image(image)
    storage.set_product_default_image(product_id, str(image.id))
    return jsonify(image.model_dump(mode="json")), 201


@app.route("/images/<path:filename>", methods=["GET"])
def serve_image(filename):
    return send_from_directory(IMAGES_DIR, filename)


def _save_generated_image(product_id: str, b64_json: str) -> DefaultImage:
    """Decode a base64 image, save it to disk, and associate it with a product."""
    image_bytes = base64.b64decode(b64_json)
    filename = f"{product_id}-default.png"
    with open(os.path.join(IMAGES_DIR, filename), "wb") as f:
        f.write(image_bytes)
    image = DefaultImage.model_validate({"image_link": f"/images/{filename}"})
    storage.save_image(image)
    storage.set_product_default_image(product_id, str(image.id))
    return image


#Loop through and generate any product default images that arent set.
@app.route("/products/generate_missing_images", methods=["POST"])
def generate_missing_default_images():
    products = storage.load_products()
    pending = [p for p in products.values() if not p.get("default_image")]

    generated = 0
    failed = 0
    errors = []

    with ThreadPoolExecutor(max_workers=min(len(pending), 10) or 1) as executor:
        future_to_product = {
            executor.submit(
                image_gen.generate_default_image, product["description"]
            ): product
            for product in pending
        }
        for future in as_completed(future_to_product):
            product = future_to_product[future]
            product_id = product["id"]
            try:
                b64_json = future.result()
                with _file_lock:
                    _save_generated_image(product_id, b64_json)
                generated += 1
            except Exception as e:
                failed += 1
                logger.exception(
                    "Failed to generate default image for product '%s'", product_id
                )
                errors.append({"product_id": product_id, "message": str(e)})

    return jsonify(
        {
            "generated": generated,
            "failed": failed,
            "skipped": len(products) - len(pending),
            "errors": errors,
        }
    )


@app.route("/products/<product_id>/generate_image", methods=["POST"])
def generate_default_image(product_id):
    product = storage.get_product_by_id(product_id)
    if product is None:
        return jsonify({"error": f"Product '{product_id}' not found"}), 404

    try:
        b64_json = image_gen.generate_default_image(product["description"])
        image = _save_generated_image(product_id, b64_json)
        return jsonify({"image": image.model_dump(mode="json")}), 201
    except Exception as e:
        logger.exception(
            "Failed to generate default image for product '%s'", product_id
        )
        return jsonify({"error": str(e)}), 500


# ── Brief endpoints ────────────────────────────────────────────────────────


@app.route("/briefs", methods=["POST"])
def submit_briefs():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    products = storage.load_products()
    briefs = []

    try:
        for brief_data in data:
            brief = Brief.model_validate(brief_data)
            missing = [pid for pid in brief.product_ids if pid not in products]
            if missing:
                return jsonify({"error": f"Unknown product ID(s): {missing}"}), 400
            briefs.append(brief)
    except ValidationError as e:
        return jsonify({"error": format_validation_error(e)}), 400

    storage.save_briefs(briefs)
    return jsonify([b.model_dump(mode="json") for b in briefs]), 201


@app.route("/briefs", methods=["GET"])
def get_briefs():
    return jsonify(storage.load_briefs())


@app.route("/briefs/<brief_id>", methods=["GET"])
def get_brief(brief_id):
    brief = storage.get_brief_by_id(brief_id)
    if brief is None:
        return jsonify({"error": f"Brief '{brief_id}' not found"}), 404

    products = storage.load_products()
    images = storage.load_images()

    brief["products"] = [
        resolve_product_image(products[pid], images)
        for pid in brief.get("product_ids", [])
        if pid in products
    ]

    brief["localized_images"] = [
        img
        for img in storage.load_localized_images().values()
        if img.get("brief_id") == brief_id
    ]

    return jsonify(brief)


# ── Localized image endpoints ──────────────────────────────────────────────


def _generate_localized_variants(
    product: dict, brief: dict
) -> tuple[str, str, str, str]:
    """Run all three OpenAI API calls for a product+brief pair.

    Returns (b64_square, b64_landscape, b64_portrait, prompt).
    Contains no file I/O so it is safe to call from worker threads concurrently.
    """
    prompt = image_gen.generate_prompt(
        brief["target_region_market"],
        brief["target_audience"],
        brief["campaign_message"],
        product["description"],
    )
    b64_square = image_gen.generate_localized_image(product, brief)
    with ThreadPoolExecutor(max_workers=2) as executor:
        future_landscape = executor.submit(
            image_gen.resize_image, b64_square, LANDSCAPE
        )
        future_portrait = executor.submit(image_gen.resize_image, b64_square, PORTRAIT)
        b64_landscape = future_landscape.result()
        b64_portrait = future_portrait.result()
    return b64_square, b64_landscape, b64_portrait, prompt


def _generate_localized_for_product(product: dict, brief: dict, brief_id: str) -> dict:
    """Generate and save all three variants for a product+brief pair."""
    b64_square, b64_landscape, b64_portrait, prompt = _generate_localized_variants(
        product, brief
    )
    return _save_localized_image(
        product["id"], brief_id, brief, b64_square, b64_landscape, b64_portrait, prompt
    )


def _save_localized_image(
    product_id: str,
    brief_id: str,
    brief: dict,
    b64_square: str,
    b64_landscape: str,
    b64_portrait: str,
    generation_prompt: str,
) -> dict:
    """Decode, save and register all three aspect-ratio variants of a localized image."""
    brief_dir = os.path.join(SHARED_DIR, brief_id)
    os.makedirs(brief_dir, exist_ok=True)

    def _write(b64: str, filename: str) -> str:
        with open(os.path.join(brief_dir, filename), "wb") as f:
            f.write(base64.b64decode(b64))
        return f"/shared/{brief_id}/{filename}"

    image_link = _write(b64_square, f"{product_id}-square.png")
    image_link_landscape = _write(b64_landscape, f"{product_id}-landscape.png")
    image_link_portrait = _write(b64_portrait, f"{product_id}-portrait.png")

    image = LocalizedImage.model_validate(
        {
            "product_id": product_id,
            "brief_id": brief_id,
            "image_link": image_link,
            "image_link_landscape": image_link_landscape,
            "image_link_portrait": image_link_portrait,
            "target_region_market": brief["target_region_market"],
            "target_audience": brief["target_audience"],
            "campaign_message": brief["campaign_message"],
            "generation_prompt": generation_prompt,
            "model_used": GEN_MODEL,
        }
    )

    image_data = image.model_dump(mode="json")
    storage.save_localized_image(image_data)
    storage.add_product_localized_image(product_id, str(image.id))
    return image_data


@app.route(
    "/briefs/<brief_id>/products/<product_id>/generate_localized_image",
    methods=["POST"],
)
def generate_localized_image(brief_id, product_id):
    products = storage.load_products()
    if product_id not in products:
        return jsonify({"error": f"Product '{product_id}' not found"}), 404

    brief = storage.get_brief_by_id(brief_id)
    if brief is None:
        return jsonify({"error": f"Brief '{brief_id}' not found"}), 404

    product = resolve_product_image(products[product_id])
    if not product.get("default_image"):
        return jsonify(
            {"error": "Product has no default image. Generate or upload one first."}
        ), 400

    try:
        image_data = _generate_localized_for_product(product, brief, brief_id)
        return jsonify({"image": image_data}), 201
    except Exception as e:
        logger.exception(
            "Failed to generate localized image for product '%s' brief '%s'",
            product_id,
            brief_id,
        )
        return jsonify({"error": str(e)}), 500


@app.route(
    "/briefs/<brief_id>/generate_missing_localized_images",
    methods=["POST"],
)
def generate_missing_localized_images(brief_id):
    brief = storage.get_brief_by_id(brief_id)
    if brief is None:
        return jsonify({"error": f"Brief '{brief_id}' not found"}), 404

    products = storage.load_products()
    localized_images = storage.load_localized_images()

    existing_pairs = {
        (img["product_id"], img["brief_id"]) for img in localized_images.values()
    }

    pending = [
        resolve_product_image(products[pid])
        for pid in brief.get("product_ids", [])
        if pid in products and (pid, brief_id) not in existing_pairs
    ]

    skipped = len(brief.get("product_ids", [])) - len(pending)
    generated = 0
    failed = 0
    errors = []

    no_image = [p for p in pending if not p.get("default_image")]
    actionable = [p for p in pending if p.get("default_image")]

    for p in no_image:
        failed += 1
        errors.append(
            {"product_id": p["id"], "message": "No default image — skipping."}
        )

    with ThreadPoolExecutor(max_workers=min(len(actionable), 10) or 1) as executor:
        future_to_product = {
            executor.submit(_generate_localized_variants, product, brief): product
            for product in actionable
        }
        for future in as_completed(future_to_product):
            product = future_to_product[future]
            product_id = product["id"]
            try:
                b64_square, b64_landscape, b64_portrait, prompt = future.result()
                with _file_lock:
                    _save_localized_image(
                        product_id,
                        brief_id,
                        brief,
                        b64_square,
                        b64_landscape,
                        b64_portrait,
                        prompt,
                    )
                generated += 1
            except Exception as e:
                failed += 1
                logger.exception(
                    "Failed to generate localized image for product '%s' brief '%s'",
                    product_id,
                    brief_id,
                )
                errors.append({"product_id": product_id, "message": str(e)})

    return jsonify(
        {
            "generated": generated,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
        }
    )


# ── Frontend static serving ────────────────────────────────────────────────


@app.route("/favicon.png")
def serve_favicon():
    return send_from_directory(FRONTEND_DIR, "favicon.png")


@app.route("/shared/<brief_id>/<filename>")
def serve_shared_image(brief_id, filename):
    return send_from_directory(os.path.join(SHARED_DIR, brief_id), filename)


@app.route("/dist/<path:filename>")
def serve_dist(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, "dist"), filename)


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    return send_file(os.path.join(FRONTEND_DIR, "index.html"))
