#!/bin/bash
# 스테파니 Talent 실행 스크립트
# 실행: ./run.sh

set -e
cd "$(dirname "$0")"
echo "[경로] $(pwd)"

# .env 확인
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "⚠️  .env 파일에 AOAI_API_KEY를 입력 후 다시 실행하세요."
    exit 1
fi

# STEP 1: FAISS 인덱스 (없을 때만 빌드)
if [ ! -d "data/faiss_index" ]; then
    echo "========================================"
    echo "  [1/3] FAISS 인덱스 빌드 (최초 1회)"
    echo "  구성원별 임베딩 API 호출 — 약 2~3분 소요"
    echo "========================================"
    python -m app.rag.ingest
    echo "✅ 인덱스 빌드 완료"
else
    echo "[1/3] FAISS 인덱스 존재 — 빌드 생략"
fi

# STEP 2: FastAPI 백엔드
echo "[2/3] FastAPI 서버 시작 → http://localhost:8000"
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!
sleep 2

# STEP 3: Streamlit UI
echo "[3/3] Streamlit UI 시작 → http://localhost:8501"
streamlit run frontend/streamlit_app.py \
    --server.port 8501 \
    --server.address 0.0.0.0 \
    --browser.gatherUsageStats false &
UI_PID=$!

echo ""
echo "========================================"
echo "  ✅ 서비스 실행 완료"
echo "  UI:  http://localhost:8501"
echo "  API: http://localhost:8000/docs"
echo "  종료: Ctrl+C"
echo "========================================"

trap "echo '종료 중...'; kill $API_PID $UI_PID 2>/dev/null" INT TERM
wait $API_PID $UI_PID
