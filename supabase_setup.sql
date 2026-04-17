-- =============================================
-- Supabase Setup for AI Semantic Search System
-- Run this in the Supabase SQL Editor
-- =============================================

-- 1. Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Create products table
CREATE TABLE IF NOT EXISTS products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_id TEXT UNIQUE NOT NULL,
    original_image_url TEXT,
    supabase_image_path TEXT,
    description TEXT,
    color TEXT,
    sizes JSONB DEFAULT '[]'::jsonb,
    gemini_description TEXT,
    combined_text TEXT,
    image_embedding vector(768),
    text_embedding vector(768),
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- 3. Create search_logs table (optional - for tracking searches)
CREATE TABLE IF NOT EXISTS search_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT,
    query_image_url TEXT,
    query_text TEXT,
    results JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Add query_text on existing projects that created search_logs before this column existed
ALTER TABLE search_logs ADD COLUMN IF NOT EXISTS query_text TEXT;

-- 4. Create indexes for vector similarity search
-- IVFFlat is suitable for < 1000 images
CREATE INDEX IF NOT EXISTS idx_products_image_embedding
ON products USING ivfflat (image_embedding vector_cosine_ops) WITH (lists = 10);

CREATE INDEX IF NOT EXISTS idx_products_text_embedding
ON products USING ivfflat (text_embedding vector_cosine_ops) WITH (lists = 10);

-- 5. Create index on external_id for fast lookups
CREATE INDEX IF NOT EXISTS idx_products_external_id ON products (external_id);

-- 6. Auto-update updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_updated_at
    BEFORE UPDATE ON products
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 7. Hybrid similarity search function
CREATE OR REPLACE FUNCTION search_similar_products(
    query_image_embedding vector(768),
    query_text_embedding vector(768),
    image_weight FLOAT DEFAULT 0.6,
    text_weight FLOAT DEFAULT 0.4,
    image_threshold FLOAT DEFAULT 0.25,
    text_threshold FLOAT DEFAULT 0.25,
    match_count INT DEFAULT 5
)
RETURNS TABLE (
    product_external_id TEXT,
    image_similarity FLOAT,
    text_similarity FLOAT,
    combined_score FLOAT
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        p.external_id AS product_external_id,
        (1 - (p.image_embedding <=> query_image_embedding))::FLOAT AS image_similarity,
        (1 - (p.text_embedding <=> query_text_embedding))::FLOAT AS text_similarity,
        (
            image_weight * (1 - (p.image_embedding <=> query_image_embedding)) +
            text_weight * (1 - (p.text_embedding <=> query_text_embedding))
        )::FLOAT AS combined_score
    FROM products p
    WHERE
        p.image_embedding IS NOT NULL
        AND p.text_embedding IS NOT NULL
        AND (
            (1 - (p.image_embedding <=> query_image_embedding)) >= image_threshold
            OR (1 - (p.text_embedding <=> query_text_embedding)) >= text_threshold
        )
    ORDER BY combined_score DESC
    LIMIT match_count;
END;
$$;
