"""
Evaluator Agent
역할: 후보 인력별 적합도 점수화 (4개 기준, 100점 만점)
기법: Role-based + Step-back + Structured Output

langchain 1.0 호환:
  - PydanticOutputParser: langchain_core.output_parsers
  - model_dump_json → 동일 (pydantic 2.x)
"""
import os
import json
from pydantic import BaseModel, Field
from typing import List
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from app.schemas.models import JobRequirement, EmployeeProfile, CandidateScore
from dotenv import load_dotenv

load_dotenv()


class EvaluationBatch(BaseModel):
    """Evaluator 출력 래퍼"""
    candidates: List[CandidateScore]


SYSTEM_PROMPT = """\
당신은 공정하고 객관적인 인력 배치 심사관입니다.
제시된 업무 요건과 후보 인력 목록을 분석하여 각 후보의 적합도를 정확하게 평가합니다.

[평가 기준 — 총 100점]
1. 기술 일치도    (40점): required_skills 보유 여부 중심, preferred_skills 보유 시 가산
2. 경력 적합도    (30점): min_years_exp 대비 실제 경력, preferred_position 레벨 적합성
3. 프로젝트 유사성 (20점): domain_keywords 관련 프로젝트 경험 보유 여부
4. 가용성         (10점): availability=true이면 10점, false이면 0점

[Step-back 지시]
먼저 이 요건에서 가장 핵심이 되는 역량이 무엇인지 파악한 뒤,
그 관점에서 각 후보를 공정하게 평가하세요.

[출력 규칙]
- skills, years_exp, availability, available_from은 원본 데이터 그대로 복사하세요.
- strengths는 요건 관점의 실제 강점 2~4개로 작성하세요.
- concerns는 부족한 점 0~2개로 작성하세요 (없으면 빈 리스트).
- skill_score + experience_score + project_score + availability_score = total_score 이어야 합니다.

{format_instructions}
"""

USER_PROMPT = """\
[업무 요건]
{job_requirement}

[후보 인력 목록]
{candidates}

위 기준에 따라 각 후보를 평가하세요.
"""


def run_evaluator(
    job_req: JobRequirement,
    candidates: list[EmployeeProfile],
) -> list[CandidateScore]:
    if not candidates:
        return []

    llm = AzureChatOpenAI(
        azure_endpoint=os.environ["AOAI_ENDPOINT"],
        api_key=os.environ["AOAI_API_KEY"],
        azure_deployment=os.environ.get("AOAI_DEPLOY_GPT4O", "gpt-4o"),
        api_version="2024-02-01",
        temperature=0,
        max_tokens=3000,
    )

    parser = PydanticOutputParser(pydantic_object=EvaluationBatch)
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human",  USER_PROMPT),
    ])
    chain = prompt | llm | parser

    result = chain.invoke({
        "job_requirement": job_req.model_dump_json(indent=2),
        "candidates":      json.dumps(
            [c.model_dump() for c in candidates], ensure_ascii=False, indent=2
        ),
        "format_instructions": parser.get_format_instructions(),
    })

    return sorted(result.candidates, key=lambda x: x.total_score, reverse=True)
