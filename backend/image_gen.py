import base64
import io
import logging
import os

from openai import OpenAI

logger = logging.getLogger(__name__)

GEN_MODEL = "gpt-image-1.5"
IMAGE_QUALITY = "medium"

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY environment variable is not set")

SQUARE = "1024x1024"
LANDSCAPE = "1536x1024"
PORTRAIT = "1024x1536"


DEFAULT_IMAGE_CONTEXT = (
    "A generic product image. Nothing but the product described, "
    "on a white background. This is the image description: "
)

RESIZE_PROMPT = (
    "Resize this image to the target dimensions. "
    "Extend or fill the canvas as needed while preserving "
    "the original content, composition, and style."
)


class ImageGen:
    def __init__(self, images_dir: str = "") -> None:
        """Initialise the OpenAI client.

        Args:
            images_dir: Absolute path to the directory where product images are
                stored on disk. Required when calling generate_localized_images.
        """
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.images_dir = images_dir

    def generate_localized_image(self, product: dict, brief: dict) -> str:
        """Generate a localised campaign image by editing the product's default
        image according to the brief's region, audience and message.

        Args:
            product: Product dict containing at minimum "description" and
                "default_image" (a resolved image dict with "image_link").
            brief: Brief dict containing "target_region_market",
                "target_audience", and "campaign_message".

        Returns:
            Base64-encoded PNG string of the generated image.

        Raises:
            ValueError: If required fields are missing or the image file cannot
                be resolved.
            Exception: If the API call fails.
        """
        # ── Input validation ───────────────────────────────────────────────

        for key in ("description", "default_image"):
            if not product.get(key):
                raise ValueError(f"product is missing required field: '{key}'")

        for key in ("target_region_market", "target_audience", "campaign_message"):
            if not brief.get(key):
                raise ValueError(f"brief is missing required field: '{key}'")

        default_image = product["default_image"]
        if not isinstance(default_image, dict) or not default_image.get("image_link"):
            raise ValueError(
                "product['default_image'] must be a resolved image dict with 'image_link'"
            )

        # ── Resolve the image URL path to a real filesystem path ───────────

        image_link = default_image["image_link"]  # e.g. "/images/abc.png"
        filename = os.path.basename(image_link)
        image_path = os.path.join(self.images_dir, filename)

        if not os.path.exists(image_path):
            raise ValueError(
                f"Image file not found on disk: {image_path}. "
                "Ensure images_dir is set correctly and the file has been saved."
            )

        # ── Build prompt and call the API ──────────────────────────────────

        prompt = self.generate_prompt(
            brief["target_region_market"],
            brief["target_audience"],
            brief["campaign_message"],
            product["description"],
        )
        with open(image_path, "rb") as image_file:
            response = self.client.images.edit(
                model=GEN_MODEL,
                image=[image_file],
                prompt=prompt,
                quality=IMAGE_QUALITY,
                size=SQUARE,
            )

        logger.info("Localized image generation complete")
        return response.data[0].b64_json

    @staticmethod
    def generate_prompt(
        target_region_market: str,
        target_audience: str,
        campaign_message: str,
        description: str,
    ) -> str:
        """Build a localised campaign image prompt from brief and product fields.

        Args:
            target_region_market: The target region or market for the campaign.
            target_audience: Description of the intended audience.
            campaign_message: The core message the campaign should convey.
            description: Product description.

        Returns:
            A fully assembled prompt string ready to pass to the images API.
        """
        context = (
            "IMPORTANT: Take the uploaded image and use it to generate an image "
            "for an online marketing campaign for the following TARGET_REGION. "
            "It must appeal to the provided TARGET_AUDIENCE and encompass the "
            "concepts and feelings of the CAMPAIGN_MESSAGE. "
            "The features of this product are described by DESCRIPTION. "
            "The CAMPAIGN_MESSAGE MUST also be displayed on the image."
        )

        return (
            f"{context} "
            f"TARGET_REGION: {target_region_market}, "
            f"TARGET_AUDIENCE: {target_audience}, "
            f"CAMPAIGN_MESSAGE: {campaign_message}, "
            f"DESCRIPTION: {description}"
        )

    def resize_image(self, b64_json: str, size: str) -> str:
        """Resize an image to a different aspect ratio using the OpenAI images API.

        Args:
            b64_json: Base64-encoded PNG string of the source image.
            size: Target dimensions, e.g. "1536x1024" (landscape),
                "1024x1536" (portrait), or "1024x1024" (square).

        Returns:
            Base64-encoded PNG string of the resized image.

        Raises:
            ValueError: If b64_json is empty.
            Exception: If the API call fails.
        """
        if not b64_json:
            raise ValueError("b64_json must be a non-empty string")

        image_bytes = base64.b64decode(b64_json)
        image_file = io.BytesIO(image_bytes)
        image_file.name = "image.png"

        response = self.client.images.edit(
            model=GEN_MODEL,
            image=image_file,
            prompt=RESIZE_PROMPT,
            quality=IMAGE_QUALITY,
            size=size,
        )

        logger.info("Image resize complete: %s", size)
        return response.data[0].b64_json

    def generate_default_image(self, prompt: str) -> str:
        """Generate a default product image and return the base64-encoded PNG.

        Args:
            prompt: A description of the product to generate an image for.

        Returns:
            Base64-encoded PNG string of the generated image.

        Raises:
            ValueError: If the prompt is empty.
            Exception: If the API call fails.
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string")

        prompt_with_context = f"IMPORTANT: {DEFAULT_IMAGE_CONTEXT}{prompt}"

        response = self.client.images.generate(
            model=GEN_MODEL,
            prompt=prompt_with_context,
            size=SQUARE,
        )

        logger.info("Image generation complete")
        return response.data[0].b64_json
