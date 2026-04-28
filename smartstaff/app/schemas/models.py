from pydantic import BaseModel, Field
from typing import List, Optional
from typing_extensions import TypedDict


# ──────────────────────────────────────────────────────────────────────────────
# 도메인 모델
# ──────────────────────────────────────────────────────────────────────────────

class JobRequirement(BaseModel):
    """업무 요건 구조체 — Query Analyst Agent 출력"""
    required_skills: List[str] = Field(description="반드시 필요한 기술 스택")
    preferred_skills: List[str] = Field(default_factory=list, description="있으면 좋은 기술 스택")
    min_years_exp: int = Field(default=0, ge=0, description="최소 경력 연수")
    preferred_position: Optional[str] = Field(default=None, description="선호 직책")
    availability_required: bool = Field(default=True, description="즉시 투입 필수 여부")
    domain_keywords: List[str] = Field(default_factory=list, description="업무 도메인 키워드")
    summary: str = Field(description="요건 한 줄 요약")


class EmployeeProfile(BaseModel):
    """구성원 역량 프로파일"""
    emp_id: str
    name: str
    department: str
    position: str
    years_exp: int
    skills: List[str]
    certifications: List[str]
    project_history: List[str]
    availability: bool
    available_from: str
    profile_summary: str


class CandidateScore(BaseModel):
    """후보 인력 평가 결과 — Evaluator Agent 출력"""
    emp_id: str
    name: str
    department: str
    position: str
    years_exp: int = 0
    skills: List[str] = Field(default_factory=list)
    availability: bool = True
    available_from: str = ""
    total_score: float = Field(ge=0, le=100)
    skill_score: float = Field(ge=0, le=40)
    experience_score: float = Field(ge=0, le=30)
    project_score: float = Field(ge=0, le=20)
    availability_score: float = Field(ge=0, le=10)
    strengths: List[str]
    concerns: List[str] = Field(default_factory=list)
    reasoning: str


class RecommendationReport(BaseModel):
    """최종 추천 보고서"""
    query_summary: str
    top_candidates: List[CandidateScore]
    narrative_report: str
    total_candidates_reviewed: int


# ──────────────────────────────────────────────────────────────────────────────
# API 스키마
# ──────────────────────────────────────────────────────────────────────────────

class RecommendRequest(BaseModel):
    query: str = Field(min_length=5)
    top_k: int = Field(default=3, ge=1, le=10)
    require_availability: bool = Field(default=True)


# ──────────────────────────────────────────────────────────────────────────────
# LangGraph State (TypedDict)
# ──────────────────────────────────────────────────────────────────────────────

class GraphState(TypedDict, total=False):
    user_query: str
    top_k: int
    require_availability: bool
    job_requirement: Optional[JobRequirement]
    retrieved_candidates: List[EmployeeProfile]
    scored_candidates: List[CandidateScore]
    final_report: Optional[RecommendationReport]
    error: Optional[str]
