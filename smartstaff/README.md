# 🎯 스테파니 Talent
> **AI 기반 인력 추천 Agent 시스템**  
> LangGraph Multi-Agent + RAG + FastAPI + Streamlit

적재적소적기(適材適所適期) — PM/팀장이 자연어로 업무 요건을 입력하면  
AI Agent가 조직 내 최적 인재를 자동으로 탐색·평가·추천합니다.

---

## 🚀 빠른 시작

### 1. 환경 준비
```bash
# 저장소 클론 또는 압축 해제 후
cd smartstaff-recommender

# 패키지 설치
pip install -r requirements.txt

# 환경변수 설정
cp .env.example .env
# .env 파일에 실제 AOAI_API_KEY 입력
```

### 2. FAISS 인덱스 초기화 (최초 1회)
```bash
python -m app.rag.ingest
```

### 3. 서비스 실행
```bash
# 방법 A: 스크립트 한 번에 실행
./run.sh

# 방법 B: 수동 실행
# 터미널 1 — FastAPI 백엔드
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 터미널 2 — Streamlit UI
streamlit run frontend/streamlit_app.py
```

### 4. 접속
| 서비스 | 주소 |
|--------|------|
| Streamlit UI | http://localhost:8501 |
| FastAPI Docs  | http://localhost:8000/docs |
| Health Check  | http://localhost:8000/api/health |

---

## 🐳 Docker 실행 (선택)
```bash
docker-compose up --build
```

---

## 🏗️ 시스템 아키텍처

```
사용자 (PM / 팀장)
    ↓ 자연어 요건 입력
[Streamlit UI  :8501]
    ↓ POST /api/recommend
[FastAPI Server :8000]
    ↓ LangGraph invoke
┌─────────────────────────────────────────┐
│  ① Supervisor    — 요청 수신·계획 수립  │
│  ② Query Analyst — 자연어 → 구조화 요건 │
│  ③ RAG Retriever — FAISS 유사도 검색   │
│  ④ Evaluator     — 4기준 점수화·순위   │
│  ⑤ Report Writer — 서술형 보고서 생성  │
└─────────────────────────────────────────┘
    ↓ 벡터 검색 / LLM 호출
[FAISS Vector DB] + [Azure OpenAI GPT-4o]
```

---

## 🤖 Multi-Agent 역할 정의

| # | Agent | 역할 | 프롬프트 전략 |
|---|-------|------|--------------|
| 1 | Supervisor | 오케스트레이터, 로깅 | — |
| 2 | Query Analyst | 자연어 → JobRequirement | Role + Few-shot + CoT |
| 3 | RAG Retriever | FAISS 검색 + 가용성 필터 | Tool Calling |
| 4 | Evaluator | 기술·경력·프로젝트·가용성 점수화 | Role + Step-back + Structured Output |
| 5 | Report Writer | 마크다운 추천 보고서 생성 | Role + 출력 템플릿 |

---

## 📁 디렉토리 구조

```
smartstaff-recommender/
├── app/
│   ├── main.py                  # FastAPI 진입점
│   ├── api/
│   │   └── recommend.py         # POST /api/recommend
│   ├── agents/
│   │   ├── supervisor.py        # Supervisor Agent
│   │   ├── query_analyst.py     # Query Analyst Agent
│   │   ├── rag_retriever.py     # RAG Retriever Agent
│   │   ├── evaluator.py         # Evaluator Agent
│   │   └── report_writer.py     # Report Writer Agent
│   ├── rag/
│   │   ├── ingest.py            # 데이터 전처리 + FAISS 인덱싱
│   │   └── vectorstore.py       # FAISS 싱글턴 + 검색
│   ├── schemas/
│   │   └── models.py            # Pydantic 스키마 (JobRequirement 등)
│   └── graph/
│       └── workflow.py          # LangGraph StateGraph 정의
├── data/
│   ├── employees.json           # 구성원 역량 샘플 DB (10명)
│   └── faiss_index/             # FAISS 인덱스 (자동 생성)
├── frontend/
│   └── streamlit_app.py         # Streamlit UI
├── .env.example                 # 환경변수 템플릿
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── run.sh                       # 원클릭 실행 스크립트
```

---

## 📊 평가 기준

| 항목 | 배점 | 설명 |
|------|------|------|
| 기술 일치도 | 40점 | required_skills 보유 여부 |
| 경력 적합도 | 30점 | 최소 경력 연수·직책 레벨 |
| 프로젝트 유사성 | 20점 | 도메인 키워드 관련 프로젝트 이력 |
| 가용성 | 10점 | 즉시 투입 가능 여부 |

---

## 🔧 환경변수 설명

```env
AOAI_ENDPOINT              # Azure OpenAI 엔드포인트 URL
AOAI_API_KEY               # API 인증 키 (절대 노출 금지)
AOAI_DEPLOY_GPT4O          # GPT-4o 배포명 (기본: gpt-4o)
AOAI_DEPLOY_EMBED_3_LARGE  # 임베딩 모델 배포명
```
