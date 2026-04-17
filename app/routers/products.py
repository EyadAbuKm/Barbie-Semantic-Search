import logging

from fastapi import APIRouter, Depends, HTTPException, status
from app.dependencies import verify_api_key

from app.models.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    DeleteResponse,
)
from app.services import search_service, supabase_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
)
async def create_product(product: ProductCreate):
    existing = await supabase_service.get_product_by_external_id(product.external_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Product with external_id '{product.external_id}' already exists",
        )

    try:
        result = await search_service.process_new_product(
            external_id=product.external_id,
            image_url=str(product.image_url),
            description=product.description,
            color=product.color,
            sizes=product.sizes,
        )
        return result
    except Exception as e:
        logger.exception("Failed to process product")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process product: {str(e)}",
        )


@router.put(
    "/{external_id}",
    response_model=ProductResponse,
    dependencies=[Depends(verify_api_key)],
)
async def update_product(external_id: str, product: ProductUpdate):
    try:
        result = await search_service.process_update_product(
            external_id=external_id,
            image_url=str(product.image_url) if product.image_url else None,
            description=product.description,
            color=product.color,
            sizes=product.sizes,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.exception("Failed to update product")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update product: {str(e)}",
        )


@router.delete(
    "/{external_id}",
    response_model=DeleteResponse,
    dependencies=[Depends(verify_api_key)],
)
async def delete_product(external_id: str):
    deleted = await supabase_service.delete_product(external_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with external_id '{external_id}' not found",
        )
    return DeleteResponse(message=f"Product '{external_id}' deleted successfully")
