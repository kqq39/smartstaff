"""
FastAPI 추천 엔드포인트
POST /api/recommend  →  RecommendationReport
"""
import time
from fastapi import APIRouter, HTTPException
from app.schemas.models import RecommendRequest, RecommendationReport
from app.graph.workflow import run_recommendation

router = APIRouter(prefix="/api", tags=["recommend"])


@router.post("/recommend", response_model=RecommendationReport)
async def recommend(req: RecommendRequest):
    start = time.time()
    try:
        result = run_recommendation(
            user_query=req.query,
            top_k=req.top_k,
            require_availability=req.require_availability,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"파이프라인 실행 오류: {e}")

    if result.get("error"):
        raise HTTPException(status_code=422, detail=result["error"])

    report = result.get("final_report")
    if not report:
        raise HTTPException(status_code=404, detail="추천 결과를 생성하지 못했습니다.")

    elapsed = time.time() - start
    print(f"[API] /recommend 완료 ({elapsed:.1f}s)")
    return report


@router.get("/health")
async def health():
    return {"status": "ok", "service": "스테파니 Talent"}
