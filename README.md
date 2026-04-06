# Social Ad Campaign

> 📖 **[API Reference](API.md)** — full endpoint documentation with example requests and responses.

A web application for generating localised social media campaign images using AI. Upload products, create campaign briefs, and generate square, landscape, and portrait images tailored to your target region and audience.

---

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- An [OpenAI API key](https://platform.openai.com/api-keys) with access to `gpt-image-1.5`

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/adobe/social_ad_campaign.git
cd social_ad_campaign
```

### 2. Create your `.env` file

Copy the example env file and add your OpenAI API key:

```bash
cp .env.example .env
```

Then open `.env` and replace the placeholder with your real key:

```env
OPENAI_API_KEY=sk-your-real-key-here
```

> `.env` is gitignored and will never be committed.

### 3. Build and start the app

```bash
docker compose up --build
```

The first build will take a minute or two as it installs Python and Node dependencies and compiles the frontend.

To run in the background:

```bash
docker compose up --build -d
```

---

## Accessing the webapp

Once the container is running, open your browser and go to:

```
http://localhost:8080
```

---

## Stopping the app

```bash
docker compose down
```

---

## Shared folder

Generated campaign images are saved to the `./shared` directory on your host machine, organised by brief:

```
shared/
  <brief-id>/
    <product-id>-square.png
    <product-id>-landscape.png
    <product-id>-portrait.png
```

---

## Development notes

- The backend is a Flask app located in `backend/`
- The frontend is a React app located in `frontend/`
- Products and briefs are stored as JSON files in `backend/*.json` (gitignored)
- To rebuild after code changes: `docker compose up --build`


---

## Design Decisions

One of the key choices I made was to pull the Products into their own entity and share them across campaigns. It seems like the manufacturer would normally provide those, and the product should remain the same regardless of marketing targets.

I also eliminated, due to time and complexity constraints, returning completion progress status to the user. That would be one of the first things I would add going forward, and Flask makes that pretty easy.

I assumed that it was ok to use local storage, but the storage.py script could very easily be updated to point to AWS or Dropbox.

I would also like to update image_gen to point to multiple AI providers, and allow the user to switch between models and providers easily.
