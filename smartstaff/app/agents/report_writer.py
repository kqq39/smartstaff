"""
Report Writer Agent
역할: 평가 결과 → 자연어 추천 보고서 (마크다운)
기법: Role-based + 출력 구조 템플릿 명시
"""
import os
import json
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.schemas.models import JobRequirement, CandidateScore, RecommendationReport
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """\
당신은 15년 경력의 전문 HR 컨설턴트입니다.
PM과 팀장이 인력 배치 의사결정에 바로 활용할 수 있는 명확하고 설득력 있는 추천 보고서를 작성합니다.

[작성 규칙]
- 마크다운 형식으로 작성하세요.
- 각 추천 인력은 ## 섹션으로 구분하세요.
- 각 섹션에 "추천 근거", "핵심 강점", "주의사항" 세 항목을 포함하세요.
- 단순 점수 나열이 아닌 PM/팀장 시각의 실용적 인사이트를 제공하세요.
- 마지막에 ## 종합 추천 의견으로 전체 요약을 작성하세요.
"""

USER_PROMPT = """\
[업무 요건]
{query_summary}

[상위 {top_k}명 평가 결과]
{scored_candidates}

인력 추천 보고서를 작성해주세요.
"""


def run_report_writer(
    job_req: JobRequirement,
    scored_candidates: list[CandidateScore],
    top_k: int = 3,
) -> RecommendationReport:
    llm = AzureChatOpenAI(
        azure_endpoint=os.environ["AOAI_ENDPOINT"],
        api_key=os.environ["AOAI_API_KEY"],
        azure_deployment=os.environ.get("AOAI_DEPLOY_GPT4O", "gpt-4o"),
        api_version="2024-02-01",
        temperature=0.3,
        max_tokens=2000,
    )

    top_candidates = scored_candidates[:top_k]
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human",  USER_PROMPT),
    ])
    chain    = prompt | llm
    response = chain.invoke({
        "query_summary":     job_req.summary,
        "top_k":             top_k,
        "scored_candidates": json.dumps(
            [c.model_dump() for c in top_candidates], ensure_ascii=False, indent=2
        ),
    })

    return RecommendationReport(
        query_summary=job_req.summary,
        top_candidates=top_candidates,
        narrative_report=response.content,
        total_candidates_reviewed=len(scored_candidates),
    )
