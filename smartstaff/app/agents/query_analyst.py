"""
Query Analyst Agent
역할: 자연어 업무 요건 → JobRequirement 구조체 변환
기법: Role-based + Few-shot + CoT + Structured Output

langchain 1.0 호환:
  - ChatPromptTemplate: langchain_core.prompts (동일)
  - PydanticOutputParser: langchain_core.output_parsers (동일)
  - AzureChatOpenAI: langchain_openai 1.0 (api_version → openai_api_version 변경 없음,
    max_tokens → max_completion_tokens로 내부 처리되나 max_tokens도 호환)
"""
import os
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from app.schemas.models import JobRequirement
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """\
당신은 10년 이상 경력의 시니어 HR 분석가입니다.
PM이나 팀장이 제시하는 업무 요건을 체계적으로 분석하여 인력 검색에 필요한 구조화된 요건으로 변환합니다.

[분석 절차 — 반드시 이 순서로 추론하세요]
1. 요건에서 '반드시 필요한 기술(required)'과 '있으면 좋은 기술(preferred)'을 구분합니다.
2. 최소 경력 연수를 추출합니다. 명시되지 않으면 0으로 설정합니다.
3. 선호 직책 레벨을 파악합니다. 명시되지 않으면 null로 설정합니다.
4. 즉시 투입이 필요한지 여부를 판단합니다.
5. 업무 도메인 키워드를 추출합니다.
6. 전체 요건을 한 문장으로 요약합니다.

[Few-shot 예시]

예시 1)
입력: "Python과 SQL 잘하는 데이터 분석가 필요해요. 대시보드도 만들 줄 알아야 하고, 가급적 3년 이상이면 좋겠어요."
출력:
- required_skills: ["Python", "SQL"]
- preferred_skills: ["Tableau", "Power BI", "데이터 시각화"]
- min_years_exp: 3
- preferred_position: null
- availability_required: true
- domain_keywords: ["데이터 분석", "대시보드", "시각화"]
- summary: "Python/SQL 기반 데이터 분석 및 대시보드 개발 가능한 3년+ 경력자"

예시 2)
입력: "LLM, RAG, LangChain 경험 있는 AI 개발자를 찾고 있어요. FastAPI 백엔드 개발도 할 수 있어야 하고, 과장급 이상이면 좋겠습니다. 다음 달부터 바로 투입 가능해야 해요."
출력:
- required_skills: ["LLM", "RAG", "LangChain", "FastAPI"]
- preferred_skills: ["Python", "Docker", "Azure OpenAI"]
- min_years_exp: 5
- preferred_position: "과장"
- availability_required: true
- domain_keywords: ["AI 개발", "LLM 서비스", "백엔드"]
- summary: "LangChain/RAG 기반 AI 서비스 개발 및 FastAPI 백엔드 가능한 과장급 이상"

예시 3)
입력: "Kubernetes, Docker, MSA 아키텍처 경험 많은 백엔드 개발자가 필요합니다. 10년 이상 경력자로 팀 리딩도 가능해야 합니다."
출력:
- required_skills: ["Kubernetes", "Docker", "MSA"]
- preferred_skills: ["Kafka", "Java", "Spring Boot"]
- min_years_exp: 10
- preferred_position: "차장"
- availability_required: true
- domain_keywords: ["백엔드", "인프라", "MSA", "팀 리딩"]
- summary: "Kubernetes/MSA 기반 백엔드 아키텍처 및 팀 리딩 가능한 10년+ 시니어"

{format_instructions}
"""

USER_PROMPT = "다음 업무 요건을 분석해주세요:\n\n{query}"


def run_query_analyst(query: str) -> JobRequirement:
    llm = AzureChatOpenAI(
        azure_endpoint=os.environ["AOAI_ENDPOINT"],
        api_key=os.environ["AOAI_API_KEY"],
        azure_deployment=os.environ.get("AOAI_DEPLOY_GPT4O", "gpt-4o"),
        api_version="2024-02-01",
        temperature=0,
        max_tokens=1000,
    )

    parser = PydanticOutputParser(pydantic_object=JobRequirement)
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human",  USER_PROMPT),
    ])

    chain = prompt | llm | parser
    return chain.invoke({
        "query": query,
        "format_instructions": parser.get_format_instructions(),
    })
