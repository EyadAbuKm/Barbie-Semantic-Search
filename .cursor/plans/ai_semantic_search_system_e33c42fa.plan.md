---
name: AI Semantic Search System
overview: بناء نظام مستقل (Microservice) باستخدام FastAPI للبحث الدلالي عن الملابس المتشابهة عبر الصور، يعتمد على Gemini 2.0 Flash لوصف الصور و CLIP عبر Hugging Face API لتوليد Vectors، مع تخزين البيانات في Supabase (PostgreSQL + pgvector + Storage).
todos:
  - id: setup-project
    content: إنشاء هيكل المشروع + requirements.txt + .env.example + config.py
    status: completed
  - id: supabase-setup
    content: إعداد جداول Supabase + pgvector extension + دالة البحث SQL
    status: completed
  - id: gemini-service
    content: بناء خدمة Gemini 2.0 Flash لوصف الصور مع System Prompt المناسب
    status: completed
  - id: clip-service
    content: بناء خدمة CLIP عبر HuggingFace Inference API لتوليد Image + Text Embeddings
    status: completed
  - id: supabase-service
    content: بناء خدمة Supabase للتعامل مع قاعدة البيانات والتخزين
    status: completed
  - id: product-endpoints
    content: بناء endpoints المنتجات (POST, PUT, DELETE) مع pipeline كامل
    status: completed
  - id: search-endpoint
    content: بناء endpoint البحث مع Hybrid Search (صورة + نص) و thresholds
    status: completed
  - id: auth-middleware
    content: إضافة API Key authentication كـ dependency
    status: completed
  - id: docker-deploy
    content: إنشاء Dockerfile + railway.toml للنشر على Railway
    status: completed
  - id: testing-docs
    content: إنشاء README مع التوثيق + اختبار النظام
    status: completed
isProject: false
---

# AI Semantic Search System - خطة التنفيذ

## هيكل المشروع

```
Barbie/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app + startup
│   ├── config.py               # Environment variables & settings
│   ├── dependencies.py         # Auth dependency (API Key)
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── products.py         # Product CRUD endpoints
│   │   └── search.py           # Search endpoint
│   ├── services/
│   │   ├── __init__.py
│   │   ├── gemini_service.py   # Gemini 2.0 Flash integration
│   │   ├── clip_service.py     # CLIP via HuggingFace API
│   │   ├── supabase_service.py # Supabase DB + Storage
│   │   └── search_service.py   # Vector search logic
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic models
│   └── utils/
│       ├── __init__.py
│       └── image_utils.py      # Image download & processing
├── requirements.txt
├── .env.example
├── Dockerfile
├── railway.toml
└── README.md
```

## البنية العامة (Architecture)

```mermaid
flowchart TB
    subgraph external [External Systems]
        BackendApp["Backend App"]
        UserApp["User via Backend"]
    end

    subgraph service [FastAPI Microservice]
        APIGateway["API Gateway + API Key Auth"]
        ProductRouter["POST /api/products"]
        SearchRouter["POST /api/search"]
        DeleteRouter["DELETE /api/products/{id}"]
    end

    subgraph ai [AI Services]
        Gemini["Gemini 2.0 Flash"]
        CLIP["CLIP via HuggingFace API"]
    end

    subgraph storage [Supabase]
        SupaDB["PostgreSQL + pgvector"]
        SupaStorage["Supabase Storage"]
    end

    BackendApp -->|"image_url + desc + id"| APIGateway
    UserApp -->|"image + user_id"| APIGateway
    APIGateway --> ProductRouter
    APIGateway --> SearchRouter
    APIGateway --> DeleteRouter

    ProductRouter -->|"image"| Gemini
    ProductRouter -->|"image + text"| CLIP
    ProductRouter -->|"store image"| SupaStorage
    ProductRouter -->|"store data + vectors"| SupaDB

    SearchRouter -->|"user image"| Gemini
    SearchRouter -->|"image + text"| CLIP
    SearchRouter -->|"cosine similarity"| SupaDB
```

## تدفق البيانات (Data Flow)

### 1. تدفق إضافة منتج جديد

```mermaid
sequenceDiagram
    participant B as Backend
    participant API as FastAPI
    participant G as Gemini 2.0 Flash
    participant C as CLIP (HuggingFace)
    participant S as Supabase Storage
    participant DB as Supabase DB

    B->>API: POST /api/products (image_url, description, color, sizes, external_id)
    API->>S: تحميل الصورة من URL وتخزينها
    S-->>API: supabase_image_url
    API->>G: إرسال الصورة + System Prompt
    G-->>API: وصف تفصيلي للفستان (gemini_description)
    API->>API: دمج النصوص (description + color + sizes + gemini_description)
    API->>C: إرسال الصورة لتوليد Image Embedding
    C-->>API: image_vector (512D)
    API->>C: إرسال النص المدمج لتوليد Text Embedding
    C-->>API: text_vector (512D)
    API->>DB: تخزين كل البيانات + Vectors
    DB-->>API: success
    API-->>B: 201 Created + product data
```

### 2. تدفق البحث

```mermaid
sequenceDiagram
    participant B as Backend
    participant API as FastAPI
    participant G as Gemini 2.0 Flash
    participant C as CLIP (HuggingFace)
    participant DB as Supabase DB

    B->>API: POST /api/search (image_url, user_id)
    API->>G: إرسال صورة المستخدم + System Prompt
    G-->>API: وصف الصورة
    API->>C: توليد Image Embedding لصورة المستخدم
    C-->>API: query_image_vector
    API->>C: توليد Text Embedding لوصف Gemini
    C-->>API: query_text_vector
    API->>DB: بحث cosine similarity على image_vector
    DB-->>API: نتائج الصور المتشابهة + scores
    API->>DB: بحث cosine similarity على text_vector
    DB-->>API: نتائج النصوص المتشابهة + scores
    API->>API: دمج النتائج بأوزان (0.6 صورة + 0.4 نص) + تطبيق threshold
    API-->>B: أقرب 5 IDs مع نسب التشابه
```

## جداول Supabase

### جدول `products`

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID (PK, auto) | معرف داخلي |
| `external_id` | TEXT (UNIQUE, NOT NULL) | المعرف من Backend |
| `original_image_url` | TEXT | رابط الصورة الأصلي |
| `supabase_image_path` | TEXT | مسار الصورة في Supabase Storage |
| `description` | TEXT | الوصف المرسل من Backend |
| `color` | TEXT | اللون |
| `sizes` | JSONB | المقاسات المتوفرة (مثلاً ["S","M","L"]) |
| `gemini_description` | TEXT | الوصف التفصيلي من Gemini |
| `combined_text` | TEXT | النص المدمج (كل الأوصاف معاً) |
| `image_embedding` | vector(512) | CLIP Image Vector |
| `text_embedding` | vector(512) | CLIP Text Vector |
| `created_at` | TIMESTAMPTZ | تاريخ الإنشاء |
| `updated_at` | TIMESTAMPTZ | تاريخ التحديث |

### جدول `search_logs` (اختياري - لتتبع عمليات البحث)

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID (PK, auto) | معرف |
| `user_id` | TEXT | معرف المستخدم |
| `query_image_url` | TEXT | رابط صورة البحث |
| `results` | JSONB | النتائج (IDs + scores) |
| `created_at` | TIMESTAMPTZ | وقت البحث |

### إعدادات pgvector المطلوبة في Supabase

```sql
-- تفعيل pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- إنشاء index للبحث السريع (IVFFlat مناسب لأقل من 1000 صورة)
CREATE INDEX idx_products_image_embedding 
ON products USING ivfflat (image_embedding vector_cosine_ops) WITH (lists = 10);

CREATE INDEX idx_products_text_embedding 
ON products USING ivfflat (text_embedding vector_cosine_ops) WITH (lists = 10);

-- دالة البحث المخصصة
CREATE OR REPLACE FUNCTION search_similar_products(
  query_image_embedding vector(512),
  query_text_embedding vector(512),
  image_weight FLOAT DEFAULT 0.6,
  text_weight FLOAT DEFAULT 0.4,
  image_threshold FLOAT DEFAULT 0.3,
  text_threshold FLOAT DEFAULT 0.3,
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  external_id TEXT,
  image_similarity FLOAT,
  text_similarity FLOAT,
  combined_score FLOAT
)
LANGUAGE plpgsql AS $$
BEGIN
  RETURN QUERY
  SELECT 
    p.external_id,
    1 - (p.image_embedding <=> query_image_embedding) as img_sim,
    1 - (p.text_embedding <=> query_text_embedding) as txt_sim,
    (image_weight * (1 - (p.image_embedding <=> query_image_embedding)) + 
     text_weight * (1 - (p.text_embedding <=> query_text_embedding))) as combined
  FROM products p
  WHERE 
    (1 - (p.image_embedding <=> query_image_embedding)) >= image_threshold
    OR (1 - (p.text_embedding <=> query_text_embedding)) >= text_threshold
  ORDER BY combined DESC
  LIMIT match_count;
END;
$$;
```

## API Endpoints التفصيلية

### 1. `POST /api/products` - إضافة منتج

**Request:**
```json
{
  "external_id": "prod_123",
  "image_url": "https://example.com/dress.jpg",
  "description": "فستان سهرة طويل مع تطريز",
  "color": "أحمر",
  "sizes": ["S", "M", "L", "XL"]
}
```

**Response (201):**
```json
{
  "status": "success",
  "external_id": "prod_123",
  "gemini_description": "فستان سهرة أحمر طويل بقصة A-line..."
}
```

### 2. `POST /api/search` - البحث عن منتجات مشابهة

**Request:**
```json
{
  "image_url": "https://example.com/user_upload.jpg",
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
    {"external_id": "prod_123", "similarity_score": 0.81},
    {"external_id": "prod_012", "similarity_score": 0.78},
    {"external_id": "prod_345", "similarity_score": 0.75}
  ]
}
```

### 3. `DELETE /api/products/{external_id}` - حذف منتج
### 4. `PUT /api/products/{external_id}` - تحديث منتج (يعيد توليد Vectors)

## التقنيات والمكتبات

- **fastapi** + **uvicorn** - Web framework
- **supabase-py** - Supabase client (DB + Storage)
- **google-generativeai** - Gemini 2.0 Flash API
- **httpx** - HTTP client (لـ HuggingFace API + تحميل الصور)
- **Pillow** - معالجة الصور
- **numpy** - عمليات على Vectors
- **pydantic-settings** - إدارة Environment Variables
- **python-dotenv** - قراءة .env file

## CLIP عبر HuggingFace Inference API

- **Model**: `openai/clip-vit-base-patch32` (512 dimensions)
- **Endpoint للصور**: `https://api-inference.huggingface.co/models/openai/clip-vit-base-patch32`
- يتم استخدام Feature Extraction pipeline لتوليد embeddings
- لا يحتاج GPU محلي - كل العمليات عبر API

## Gemini System Prompt

```
You are a fashion expert AI assistant. Analyze the given clothing image and provide a detailed description in English that covers:

1. Type of garment (dress, blouse, skirt, etc.)
2. Style (casual, formal, evening, bohemian, etc.)
3. Silhouette and cut (A-line, fitted, flowy, etc.)
4. Neckline type
5. Sleeve type and length
6. Length of garment
7. Fabric texture (appears to be silk, cotton, etc.)
8. Pattern and prints (solid, floral, striped, etc.)
9. Color details and gradients
10. Notable design elements (embroidery, sequins, ruffles, etc.)
11. Occasion suitability

Be precise and descriptive. Focus on visual characteristics that would help match similar items.
```

## إعدادات Thresholds

- **Image similarity threshold**: 0.25 (الحد الأدنى لتشابه الصورة)
- **Text similarity threshold**: 0.25 (الحد الأدنى لتشابه النص)
- **Image weight**: 0.6 (وزن تشابه الصورة في الحساب النهائي)
- **Text weight**: 0.4 (وزن تشابه النص في الحساب النهائي)
- هذه القيم قابلة للتعديل عبر Environment Variables

## Environment Variables المطلوبة

```
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=eyJ...
SUPABASE_BUCKET=product-images
GEMINI_API_KEY=AI...
HUGGINGFACE_API_KEY=hf_...
API_KEY=your-secure-api-key-here
IMAGE_SIMILARITY_THRESHOLD=0.25
TEXT_SIMILARITY_THRESHOLD=0.25
IMAGE_WEIGHT=0.6
TEXT_WEIGHT=0.4
```

## Deployment على Railway

- ملف `Dockerfile` للبناء
- ملف `railway.toml` لإعدادات النشر
- Environment Variables تُضاف عبر Railway Dashboard
