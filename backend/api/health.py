from fastapi import APIRouter
from services.health.scorer import compute_health_score

router = APIRouter()


@router.get("/score")
async def health_score():
    return await compute_health_score()
