"""
FastAPI 서버 진입점

실행 방법 (smartstaff/ 루트에서):
  python app/main.py
  또는
  uvicorn app.main:app --host 0.0.0.0 --port 8000
"""
import sys
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api.recommend import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # FAISS 인덱스가 이미 있으면 로드, 없으면 첫 요청 때 자동 생성
    from pathlib import Path
    faiss_dir = Path(_ROOT) / "data" / "faiss_index"
    if faiss_dir.exists():
        print("[Startup] 기존 FAISS 인덱스 로드 중...")
        from app.rag.vectorstore import get_vectorstore
        get_vectorstore()
        print("[Startup] ✅ 로드 완료 — 서버 준비")
    else:
        print("[Startup] FAISS 인덱스 없음 — 먼저 아래 명령을 실행하세요:")
        print("          python -m app.rag.ingest")
    yield


app = FastAPI(
    title="스테파니 Talent API",
    description="LangGraph 기반 인력 추천 Multi-Agent 시스템",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
