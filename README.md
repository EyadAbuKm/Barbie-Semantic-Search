# AI Semantic Search - Fashion

AI-powered semantic image search for clothing items. Upload a photo of a dress and find the most similar items in the catalog.

## Architecture

- **FastAPI** microservice
- **Gemini 2.0 Flash** for AI image description
- **CLIP** (via HuggingFace Inference API) for image/text embeddings
- **Supabase** (PostgreSQL + pgvector) for vector storage and similarity search

## Setup

### 1. Supabase

1. Create a Supabase project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** and run the contents of `supabase_setup.sql`
3. Create a Storage bucket named `product-images` (set it to public or private based on your needs)

### 2. API Keys

Get the following API keys:

- **Supabase**: Project URL + `service_role` key from Settings > API
- **Gemini**: From [Google AI Studio](https://aistudio.google.com/apikey)
- **HuggingFace**: From [HuggingFace Settings](https://huggingface.co/settings/tokens)

### 3. Environment Variables

Copy `.env.example` to `.env` and fill in all values:

```bash
cp .env.example .env
```

### 4. Local Development

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### 5. Deploy to Railway

```bash
railway login
railway init
railway up
```

Set environment variables in the Railway dashboard.

## API Endpoints

All endpoints require the `X-API-Key` header (except `/health`).

### Health Check

```
GET /health
```

### Add Product

```
POST /api/products
Content-Type: application/json
X-API-Key: your-api-key

{
  "external_id": "prod_123",
  "image_url": "https://example.com/dress.jpg",
  "description": "Long evening dress with embroidery",
  "color": "Red",
  "sizes": ["S", "M", "L", "XL"]
}
```

**Response (201):**
```json
{
  "status": "success",
  "external_id": "prod_123",
  "gemini_description": "A stunning red A-line evening dress..."
}
```

### Search Similar Products

```
POST /api/search
Content-Type: application/json
X-API-Key: your-api-key

{
  "image_url": "https://example.com/user_photo.jpg",
  "user_id": "user_456"
}
```

**Response (200):**
```json
{
  "status": "success",
  "results": [
    {"external_id": "prod_789", "similarity_score": 0.92},
    {"external_id": "prod_456", "similarity_score": 0.87},
    {"external_id": "prod_123", "similarity_score": 0.81}
  ]
}
```

### Update Product

```
PUT /api/products/{external_id}
Content-Type: application/json
X-API-Key: your-api-key

{
  "description": "Updated description",
  "color": "Dark Red"
}
```

### Delete Product

```
DELETE /api/products/{external_id}
X-API-Key: your-api-key
```

## How It Works

1. **Product Ingestion**: When a product is added, the image is sent to Gemini for a detailed visual description, then CLIP generates both image and text embeddings which are stored as vectors in Supabase.

2. **Search**: When a user uploads a photo, it goes through the same pipeline (Gemini description + CLIP embeddings), then a hybrid vector search combines image similarity (weight: 0.6) and text similarity (weight: 0.4) to find the top 5 matching products.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `IMAGE_SIMILARITY_THRESHOLD` | 0.25 | Minimum image similarity score |
| `TEXT_SIMILARITY_THRESHOLD` | 0.25 | Minimum text similarity score |
| `IMAGE_WEIGHT` | 0.6 | Weight for image similarity in combined score |
| `TEXT_WEIGHT` | 0.4 | Weight for text similarity in combined score |


sed -i 's/\r$//' test_api.sh && ./test_api.sh
