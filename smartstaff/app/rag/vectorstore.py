"""
FAISS 싱글턴 래퍼 + 후보 인력 검색
"""
from __future__ import annotations
from langchain_community.vectorstores import FAISS
from app.rag.ingest import build_vectorstore, load_employees, FAISS_INDEX_DIR
from app.schemas.models import EmployeeProfile, JobRequirement

_vs: FAISS | None = None


def get_vectorstore() -> FAISS:
    global _vs
    if _vs is None:
        _vs = build_vectorstore()
    return _vs


def search_candidates(
    job_req: JobRequirement,
    top_k: int = 10,
    require_availability: bool = True,
) -> list[EmployeeProfile]:
    """
    유사도 검색 → 가용성 필터 → EmployeeProfile 리스트 반환
    """
    vs = get_vectorstore()

    # 검색 쿼리: 요건 요약 + 필수 기술
    query = f"{job_req.summary} 필요 기술: {', '.join(job_req.required_skills)}"

    # 가용성 필터 적용
    search_filter = {"availability": True} if require_availability else None
    fetch_k = top_k * 4  # 필터로 줄어드는 것을 감안해 넉넉히 가져옴

    if search_filter:
        docs = vs.similarity_search(query, k=fetch_k, filter=search_filter)
    else:
        docs = vs.similarity_search(query, k=fetch_k)

    # emp_id → EmployeeProfile 매핑 (중복 제거)
    emp_map  = {e["emp_id"]: e for e in load_employees()}
    seen_ids: set[str] = set()
    profiles: list[EmployeeProfile] = []

    for doc in docs:
        eid = doc.metadata.get("emp_id")
        if not eid or eid in seen_ids:
            continue
        emp_data = emp_map.get(eid)
        if emp_data is None:
            continue
        if require_availability and not emp_data["availability"]:
            continue
        seen_ids.add(eid)
        profiles.append(EmployeeProfile(**emp_data))
        if len(profiles) >= top_k:
            break

    return profiles
