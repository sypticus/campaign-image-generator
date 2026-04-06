import json
import os

# TODO: This should point to AWS or Dropbox API


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BRIEFS_FILE = os.path.join(BASE_DIR, "briefs.json")
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.json")
IMAGES_FILE = os.path.join(BASE_DIR, "images.json")
LOCALIZED_IMAGES_FILE = os.path.join(BASE_DIR, "localized_images.json")


# ── Internal helpers ───────────────────────────────────────────────────────


def _load_json(path: str, default):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return default


def _save_json(path: str, data) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


# ── Briefs ─────────────────────────────────────────────────────────────────


def load_briefs() -> list:
    return _load_json(BRIEFS_FILE, [])


def get_brief_by_id(brief_id: str) -> dict | None:
    return next(
        (b for b in load_briefs() if b.get("id") == brief_id),
        None,
    )


def save_briefs(new_briefs: list) -> None:
    briefs_store = {b["id"]: b for b in load_briefs()}
    for brief in new_briefs:
        data = brief.model_dump(mode="json")
        briefs_store[data["id"]] = data
    _save_json(BRIEFS_FILE, list(briefs_store.values()))


# ── Products ───────────────────────────────────────────────────────────────


def load_products() -> dict:
    return _load_json(PRODUCTS_FILE, {})


def save_products(new_products: list) -> None:
    products_store = load_products()
    for product in new_products:
        products_store[product.id] = product.model_dump(mode="json")
    _save_json(PRODUCTS_FILE, products_store)


def get_product_by_id(product_id: str) -> dict | None:
    return load_products().get(product_id)


def set_product_default_image(product_id: str, image_id: str) -> None:
    products_store = load_products()
    if product_id not in products_store:
        raise KeyError(f"Product '{product_id}' not found")
    products_store[product_id]["default_image"] = image_id
    _save_json(PRODUCTS_FILE, products_store)


# ── Images ─────────────────────────────────────────────────────────────────


def load_images() -> dict:
    return _load_json(IMAGES_FILE, {})


def save_image(image) -> None:
    images_store = load_images()
    images_store[str(image.id)] = image.model_dump(mode="json")
    _save_json(IMAGES_FILE, images_store)


# ── Localized Images ───────────────────────────────────────────────────────


def load_localized_images() -> dict:
    return _load_json(LOCALIZED_IMAGES_FILE, {})


def save_localized_image(image_data: dict) -> None:
    store = load_localized_images()
    store[image_data["id"]] = image_data
    _save_json(LOCALIZED_IMAGES_FILE, store)


def add_product_localized_image(product_id: str, image_id: str) -> None:
    products_store = load_products()
    if product_id not in products_store:
        raise KeyError(f"Product '{product_id}' not found")
    localized = products_store[product_id].get("localized_images", [])
    if image_id not in localized:
        localized.append(image_id)
    products_store[product_id]["localized_images"] = localized
    _save_json(PRODUCTS_FILE, products_store)
