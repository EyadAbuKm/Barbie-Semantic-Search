from fastapi import FastAPI
from app.routers import products, search

app = FastAPI(
    title="AI Semantic Search - Fashion",
    description="AI-powered semantic image search for clothing items using CLIP and Gemini",
    version="1.0.0",
)

app.include_router(products.router)
app.include_router(search.router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ai-semantic-search"}
