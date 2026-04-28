"""
LangGraph 1.0 기반 Multi-Agent 워크플로우

langgraph 1.0 호환:
  - StateGraph(dict) 동일
  - END: langgraph.graph.END 동일
  - add_conditional_edges: 동일
  - compile() → .invoke() 동일
"""
from langgraph.graph import StateGraph, END
from app.agents.supervisor    import run_supervisor
from app.agents.query_analyst import run_query_analyst
from app.agents.rag_retriever import run_rag_retriever
from app.agents.evaluator     import run_evaluator
from app.agents.report_writer import run_report_writer


# ── 노드 함수 ─────────────────────────────────────────────────────────────────

def supervisor_node(state: dict) -> dict:
    run_supervisor(state)
    return state


def query_analyst_node(state: dict) -> dict:
    try:
        req = run_query_analyst(state["user_query"])
        print(f"[Query Analyst] 요건 분석 완료: {req.summary}")
        return {**state, "job_requirement": req}
    except Exception as e:
        print(f"[Query Analyst] 오류: {e}")
        return {**state, "error": f"요건 분석 실패: {e}"}


def rag_retriever_node(state: dict) -> dict:
    try:
        candidates = run_rag_retriever(
            job_req=state["job_requirement"],
            top_k=state.get("top_k", 3) * 3,
            require_availability=state.get("require_availability", True),
        )
        return {**state, "retrieved_candidates": candidates}
    except Exception as e:
        print(f"[RAG Retriever] 오류: {e}")
        return {**state, "error": f"인력 검색 실패: {e}"}


def evaluator_node(state: dict) -> dict:
    try:
        scored = run_evaluator(
            job_req=state["job_requirement"],
            candidates=state["retrieved_candidates"],
        )
        best = scored[0].total_score if scored else 0
        print(f"[Evaluator] {len(scored)}명 평가 완료 | 최고점: {best:.1f}")
        return {**state, "scored_candidates": scored}
    except Exception as e:
        print(f"[Evaluator] 오류: {e}")
        return {**state, "error": f"평가 실패: {e}"}


def report_writer_node(state: dict) -> dict:
    try:
        report = run_report_writer(
            job_req=state["job_requirement"],
            scored_candidates=state["scored_candidates"],
            top_k=state.get("top_k", 3),
        )
        print("[Report Writer] 보고서 생성 완료")
        return {**state, "final_report": report}
    except Exception as e:
        print(f"[Report Writer] 오류: {e}")
        return {**state, "error": f"보고서 생성 실패: {e}"}


# ── 조건부 엣지 ──────────────────────────────────────────────────────────────

def _route(state: dict) -> str:
    return "end" if state.get("error") else "continue"


# ── 그래프 빌드 ──────────────────────────────────────────────────────────────

def build_graph():
    g = StateGraph(dict)

    g.add_node("supervisor",    supervisor_node)
    g.add_node("query_analyst", query_analyst_node)
    g.add_node("rag_retriever", rag_retriever_node)
    g.add_node("evaluator",     evaluator_node)
    g.add_node("report_writer", report_writer_node)

    g.set_entry_point("supervisor")
    g.add_edge("supervisor", "query_analyst")

    for src, dst in [
        ("query_analyst", "rag_retriever"),
        ("rag_retriever", "evaluator"),
        ("evaluator",     "report_writer"),
    ]:
        g.add_conditional_edges(src, _route, {"continue": dst, "end": END})

    g.add_edge("report_writer", END)
    return g.compile()


_graph = None

def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def run_recommendation(
    user_query: str,
    top_k: int = 3,
    require_availability: bool = True,
) -> dict:
    graph = get_graph()
    return graph.invoke({
        "user_query":           user_query,
        "top_k":                top_k,
        "require_availability": require_availability,
        "job_requirement":      None,
        "retrieved_candidates": [],
        "scored_candidates":    [],
        "final_report":         None,
        "error":                None,
    })
