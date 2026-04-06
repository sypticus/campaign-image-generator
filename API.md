# API Reference

All endpoints are served from `http://localhost:8080`.

---

## Products

### Import Products

Import one or more products. Optionally include a base64-encoded default image per product.

**`POST /products`**

```json
[
  {
    "name": "Wireless Noise-Cancelling Headphones",
    "description": "Over-ear headphones with industry-leading active noise cancellation, 30-hour battery life, and premium audio drivers.",
    "default_image_b64": "data:image/png;base64,iVBORw0KGgoAAAANS..."
  }
]
```

**Response `201`**

```json
[
  {
    "id": "wireless_noise_cancelling_headphones",
    "name": "Wireless Noise-Cancelling Headphones",
    "description": "Over-ear headphones with industry-leading active noise cancellation, 30-hour battery life, and premium audio drivers.",
    "default_image": {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "image_link": "/images/wireless_noise_cancelling_headphones-default.png"
    }
  }
]
```

---

### Get All Products

**`GET /products`**

**Response `200`**

```json
[
  {
    "id": "wireless_noise_cancelling_headphones",
    "name": "Wireless Noise-Cancelling Headphones",
    "description": "Over-ear headphones with industry-leading active noise cancellation, 30-hour battery life, and premium audio drivers.",
    "default_image": {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "image_link": "/images/wireless_noise_cancelling_headphones-default.png"
    }
  }
]
```

---

### Get a Single Product

**`GET /products/<product_id>`**

**Example:** `GET /products/wireless_noise_cancelling_headphones`

**Response `200`**

```json
{
  "id": "wireless_noise_cancelling_headphones",
  "name": "Wireless Noise-Cancelling Headphones",
  "description": "Over-ear headphones with industry-leading active noise cancellation, 30-hour battery life, and premium audio drivers.",
  "default_image": {
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "image_link": "/images/wireless_noise_cancelling_headphones-default.png"
  }
}
```

---

### Upload a Default Image

Upload a image file as the default image for a product. Accepted formats: `png`, `jpg`, `gif`, `webp`.

**`POST /products/<product_id>/default_image`**

**Content-Type:** `multipart/form-data`

| Field   | Type | Description             |
|---------|------|-------------------------|
| `image` | File | The image file to upload |

**Response `201`**

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "image_link": "/images/a1b2c3d4-e5f6-7890-abcd-ef1234567890.png"
}
```

---

### Generate a Default Image

Use AI to generate a default product image from the product's description.

**`POST /products/<product_id>/generate_image`**

No request body required.

**Response `201`**

```json
{
  "image": {
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "image_link": "/images/wireless_noise_cancelling_headphones-default.png"
  }
}
```

---

### Generate Missing Default Images

Generate default images for all products that do not yet have one. All generations run concurrently.

**`POST /products/generate_missing_images`**

No request body required.

**Response `200`**

```json
{
  "generated": 3,
  "failed": 1,
  "skipped": 2,
  "errors": [
    {
      "product_id": "portable_bluetooth_speaker",
      "message": "Image generation failed: rate limit exceeded"
    }
  ]
}
```

---

## Briefs

### Submit Briefs

Create one or more campaign briefs. Each brief must reference at least one existing product ID.

**`POST /briefs`**

```json
[
  {
    "name": "Summer Launch — APAC",
    "target_region_market": "Asia Pacific",
    "target_audience": "18-35 year old urban professionals",
    "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
    "product_ids": [
      "wireless_noise_cancelling_headphones",
      "portable_bluetooth_speaker"
    ]
  }
]
```

**Response `201`**

```json
[
  {
    "id": "summer_launch_apac",
    "name": "Summer Launch — APAC",
    "target_region_market": "Asia Pacific",
    "target_audience": "18-35 year old urban professionals",
    "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
    "product_ids": [
      "wireless_noise_cancelling_headphones",
      "portable_bluetooth_speaker"
    ]
  }
]
```

---

### Get All Briefs

**`GET /briefs`**

**Response `200`**

```json
[
  {
    "id": "summer_launch_apac",
    "name": "Summer Launch — APAC",
    "target_region_market": "Asia Pacific",
    "target_audience": "18-35 year old urban professionals",
    "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
    "product_ids": [
      "wireless_noise_cancelling_headphones"
    ]
  }
]
```

---

### Get a Single Brief

Returns the brief with its full product objects and any generated localized images.

**`GET /briefs/<brief_id>`**

**Example:** `GET /briefs/summer_launch_apac`

**Response `200`**

```json
{
  "id": "summer_launch_apac",
  "name": "Summer Launch — APAC",
  "target_region_market": "Asia Pacific",
  "target_audience": "18-35 year old urban professionals",
  "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
  "product_ids": ["wireless_noise_cancelling_headphones"],
  "products": [
    {
      "id": "wireless_noise_cancelling_headphones",
      "name": "Wireless Noise-Cancelling Headphones",
      "description": "Over-ear headphones with industry-leading active noise cancellation.",
      "default_image": {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "image_link": "/images/wireless_noise_cancelling_headphones-default.png"
      }
    }
  ],
  "localized_images": [
    {
      "id": "f1e2d3c4-b5a6-7890-abcd-ef1234567890",
      "product_id": "wireless_noise_cancelling_headphones",
      "brief_id": "summer_launch_apac",
      "image_link": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-square.png",
      "image_link_landscape": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-landscape.png",
      "image_link_portrait": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-portrait.png",
      "target_region_market": "Asia Pacific",
      "target_audience": "18-35 year old urban professionals",
      "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
      "generation_prompt": "IMPORTANT: Take the uploaded image and use it to generate an image for an online marketing campaign...",
      "model_used": "gpt-image-1.5"
    }
  ]
}
```

---

## Localized Images

### Generate a Localized Image for a Product

Generate square, landscape, and portrait campaign images for a single product within a brief. The product must have a default image set before calling this endpoint.

**`POST /briefs/<brief_id>/products/<product_id>/generate_localized_image`**

**Example:** `POST /briefs/summer_launch_apac/products/wireless_noise_cancelling_headphones/generate_localized_image`

No request body required.

**Response `201`**

```json
{
  "image": {
    "id": "f1e2d3c4-b5a6-7890-abcd-ef1234567890",
    "product_id": "wireless_noise_cancelling_headphones",
    "brief_id": "summer_launch_apac",
    "image_link": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-square.png",
    "image_link_landscape": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-landscape.png",
    "image_link_portrait": "/shared/summer_launch_apac/wireless_noise_cancelling_headphones-portrait.png",
    "target_region_market": "Asia Pacific",
    "target_audience": "18-35 year old urban professionals",
    "campaign_message": "Stay ahead this summer with cutting-edge tech that moves with you.",
    "generation_prompt": "IMPORTANT: Take the uploaded image and use it to generate an image for an online marketing campaign...",
    "model_used": "gpt-image-1.5"
  }
}
```

---

### Generate Missing Localized Images for a Brief

Generate localized images for all products in a brief that do not yet have one. All generations run concurrently. Products without a default image are skipped and counted as failures.

**`POST /briefs/<brief_id>/generate_missing_localized_images`**

**Example:** `POST /briefs/summer_launch_apac/generate_missing_localized_images`

No request body required.

**Response `200`**

```json
{
  "generated": 2,
  "failed": 1,
  "skipped": 1,
  "errors": [
    {
      "product_id": "portable_bluetooth_speaker",
      "message": "No default image — skipping."
    }
  ]
}
```

---

## Static Assets

These endpoints serve files and are used directly by the frontend.

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/images/<filename>` | Serve an uploaded product default image |
| `GET` | `/shared/<brief_id>/<filename>` | Serve a generated localized image |
| `GET` | `/favicon.png` | Serve the site favicon |