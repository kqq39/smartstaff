"""
RAG Retriever Agent
역할: JobRequirement → FAISS 검색 → 후보 인력 목록
"""
from app.schemas.models import JobRequirement, EmployeeProfile
from app.rag.vectorstore import search_candidates


def run_rag_retriever(
    job_req: JobRequirement,
    top_k: int = 10,
    require_availability: bool = True,
) -> list[EmployeeProfile]:
    """벡터 검색으로 후보 인력 반환"""
    candidates = search_candidates(
        job_req=job_req,
        top_k=top_k,
        require_availability=require_availability,
    )
    print(f"[RAG Retriever] {len(candidates)}명 후보 검색 완료")
    return candidates
