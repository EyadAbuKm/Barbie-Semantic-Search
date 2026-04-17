import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import verify_api_key
from app.models.schemas import (
    SearchRequest,
    SearchResponse,
    SearchResult,
    TextSearchRequest,
)
from app.services import search_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/search", tags=["Search"])


@router.post(
    "",
    response_model=SearchResponse,
    dependencies=[Depends(verify_api_key)],
)
async def search_similar_products(request: SearchRequest):
    try:
        results = await search_service.search_by_image(
            image_url=str(request.image_url),
            user_id=request.user_id,
        )
        return SearchResponse(
            results=[SearchResult(**r) for r in results],
        )
    except Exception as e:
        logger.exception("Search failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )


@router.post(
    "/text",
    response_model=SearchResponse,
    dependencies=[Depends(verify_api_key)],
)
async def search_products_by_text(request: TextSearchRequest):
    """Find products from a natural-language query using CLIP + Supabase pgvector."""
    try:
        results = await search_service.search_by_text(
            query=request.query,
            user_id=request.user_id,
        )
        return SearchResponse(
            results=[SearchResult(**r) for r in results],
        )
    except Exception as e:
        logger.exception("Text search failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Text search failed: {str(e)}",
        )
