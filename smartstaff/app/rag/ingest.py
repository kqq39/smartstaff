"""
구성원 역량 DB → FAISS 벡터 인덱스 구축

개선 사항:
  - 임베딩을 1건씩 순차 처리 (사내망 rate-limit 대응)
  - 각 청크마다 진행 상황 출력
  - 청크당 재시도 로직 (최대 3회, 5초 대기)
  - timeout 명시 (30초)
"""
import json
import os
import time
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv

load_dotenv()

BASE_DIR        = Path(__file__).resolve().parent.parent.parent
EMPLOYEES_PATH  = BASE_DIR / "data" / "employees.json"
FAISS_INDEX_DIR = BASE_DIR / "data" / "faiss_index"


def load_employees() -> list[dict]:
    with open(EMPLOYEES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_doc_text(emp: dict) -> str:
    skills   = ", ".join(emp.get("skills", []))
    certs    = ", ".join(emp.get("certifications", []))
    projects = " | ".join(emp.get("project_history", []))
    avail    = "가능" if emp.get("availability") else f"불가 (투입 가능일: {emp.get('available_from','')})"
    return (
        f"직원 이름: {emp['name']}\n"
        f"소속 부서: {emp['department']}\n"
        f"직책: {emp['position']}\n"
        f"경력: {emp['years_exp']}년\n"
        f"보유 기술: {skills}\n"
        f"자격증/수료: {certs}\n"
        f"프로젝트 이력: {projects}\n"
        f"투입 가능 여부: {avail}\n"
        f"프로파일 요약: {emp['profile_summary']}"
    )


def get_embeddings() -> AzureOpenAIEmbeddings:
    return AzureOpenAIEmbeddings(
        azure_endpoint=os.environ["AOAI_ENDPOINT"],
        api_key=os.environ["AOAI_API_KEY"],
        azure_deployment=os.environ.get("AOAI_DEPLOY_EMBED_3_LARGE", "text-embedding-3-large"),
        api_version="2024-02-01",
        timeout=30,          # 30초 타임아웃
        max_retries=3,       # 자동 재시도 3회
    )


def _embed_with_retry(embeddings: AzureOpenAIEmbeddings, text: str, idx: int, total: int) -> list[float]:
    """단일 텍스트 임베딩 — 실패 시 최대 3회 재시도"""
    for attempt in range(1, 4):
        try:
            result = embeddings.embed_query(text)
            print(f"  [{idx}/{total}] ✅ 임베딩 완료")
            return result
        except Exception as e:
            print(f"  [{idx}/{total}] ⚠️  시도 {attempt}/3 실패: {e}")
            if attempt < 3:
                wait = attempt * 5  # 5초, 10초 대기 후 재시도
                print(f"  {wait}초 후 재시도...")
                time.sleep(wait)
            else:
                raise RuntimeError(f"청크 {idx} 임베딩 최종 실패: {e}") from e


def build_vectorstore(force_rebuild: bool = False) -> FAISS:
    """FAISS 인덱스 빌드 또는 로드"""
    embeddings = get_embeddings()

    # 기존 인덱스 로드
    if not force_rebuild and FAISS_INDEX_DIR.exists():
        print("[RAG] 기존 FAISS 인덱스 로드 중...")
        vs = FAISS.load_local(
            str(FAISS_INDEX_DIR), embeddings,
            allow_dangerous_deserialization=True,
        )
        print("[RAG] 로드 완료 ✅")
        return vs

    # 신규 인덱스 빌드
    print("[RAG] FAISS 인덱스 빌드 시작...")
    employees = load_employees()
    print(f"[RAG] 구성원 {len(employees)}명 로드")

    documents = [
        Document(
            page_content=_build_doc_text(emp),
            metadata={
                "emp_id":         emp["emp_id"],
                "name":           emp["name"],
                "department":     emp["department"],
                "position":       emp["position"],
                "years_exp":      emp["years_exp"],
                "availability":   emp["availability"],
                "available_from": emp.get("available_from", ""),
                "skills":         ",".join(emp.get("skills", [])),
            },
        )
        for emp in employees
    ]

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks   = splitter.split_documents(documents)
    total    = len(chunks)
    print(f"[RAG] 총 {total}개 청크 생성 — 임베딩 시작 (1건씩 순차 처리)")

    # ── 핵심: 1건씩 순차 임베딩 (rate-limit 대응) ──────────────────────────
    texts      = [c.page_content for c in chunks]
    metadatas  = [c.metadata for c in chunks]
    vectors    = []

    for i, text in enumerate(texts, 1):
        vec = _embed_with_retry(embeddings, text, i, total)
        vectors.append(vec)
        time.sleep(0.3)   # 요청 간 0.3초 간격 (rate-limit 여유)

    print(f"[RAG] 전체 임베딩 완료 — FAISS 인덱스 저장 중...")

    # FAISS 인덱스 구성 (임베딩은 이미 완료, LLM 호출 없음)
    vs = FAISS.from_embeddings(
        text_embeddings=list(zip(texts, vectors)),
        embedding=embeddings,
        metadatas=metadatas,
    )

    FAISS_INDEX_DIR.mkdir(parents=True, exist_ok=True)
    vs.save_local(str(FAISS_INDEX_DIR))
    print(f"[RAG] ✅ 인덱싱 완료: {total}개 청크, {len(employees)}명")
    return vs


if __name__ == "__main__":
    build_vectorstore(force_rebuild=True)
