"""
스테파니 Talent — Streamlit UI
실행 방법 (프로젝트 루트에서):
  streamlit run frontend/streamlit_app.py
"""
import sys
import os

# 프로젝트 루트를 sys.path에 추가
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st
import requests
import json
from datetime import datetime

# ── 환경 변수 ──────────────────────────────────────────────────────────────
API_BASE = os.getenv("API_BASE", "http://localhost:8000/api")

# ── 페이지 설정 ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="스테파니 Talent",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
.hero {
    background: linear-gradient(135deg, #1E3A5F 0%, #2E75B6 100%);
    padding: 2rem 2.5rem;
    border-radius: 14px;
    color: white;
    margin-bottom: 1.8rem;
}
.hero h1 { margin: 0; font-size: 2rem; font-weight: 800; }
.hero p  { margin: 0.4rem 0 0 0; opacity: 0.88; font-size: 0.95rem; }

.card {
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    border-left: 5px solid #2E75B6;
}
.card-gold   { border-left-color: #F59E0B; }
.card-silver { border-left-color: #94A3B8; }
.card-bronze { border-left-color: #B45309; }

.badge-avail   { background:#DCFCE7; color:#166534; padding:2px 10px; border-radius:20px; font-size:0.8rem; font-weight:600; }
.badge-unavail { background:#FEE2E2; color:#991B1B; padding:2px 10px; border-radius:20px; font-size:0.8rem; font-weight:600; }
.badge-score   { background:#1E3A5F; color:#fff; padding:4px 14px; border-radius:20px; font-size:1rem; font-weight:700; }
.badge-rank    { font-size:2rem; line-height:1; }
.skill-tag     { background:#EFF6FF; color:#1D4ED8; border:1px solid #BFDBFE; border-radius:6px; padding:2px 8px; font-size:0.78rem; margin:2px; display:inline-block; }

.score-bar-bg   { background:#e2e8f0; border-radius:6px; height:8px; width:100%; }
.score-bar-fill { background:#2E75B6; border-radius:6px; height:8px; }
.section-label  { font-size:0.75rem; font-weight:700; color:#64748B; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px; }
hr.divider      { border:none; border-top:1px solid #e2e8f0; margin:0.8rem 0; }
</style>
""", unsafe_allow_html=True)


# ── 유틸 ─────────────────────────────────────────────────────────────────────
RANK_META = [
    ("🥇", "card-gold",   "#F59E0B"),
    ("🥈", "card-silver", "#94A3B8"),
    ("🥉", "card-bronze", "#B45309"),
]

def rank_meta(i):
    return RANK_META[i] if i < 3 else (f"#{i+1}", "card", "#2E75B6")

def score_bar_html(val, max_val):
    pct = min(int(val / max_val * 100), 100)
    return (
        f'<div class="score-bar-bg">'
        f'<div class="score-bar-fill" style="width:{pct}%;"></div></div>'
        f'<small style="color:#64748B;">{val:.0f} / {max_val:.0f}점</small>'
    )

def skill_tags_html(skills):
    return " ".join(f'<span class="skill-tag">{s}</span>' for s in skills[:10])


# ── 세션 초기화 ───────────────────────────────────────────────────────────────
for k, v in [("history", []), ("last_report", None), ("query_input", "")]:
    if k not in st.session_state:
        st.session_state[k] = v


# ── 사이드바 ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ 검색 설정")
    top_k        = st.slider("추천 인원 수", 1, 10, 3)
    require_avail = st.toggle("투입 가능 인력만", value=True)

    st.markdown("---")
    st.markdown("### 💡 빠른 입력 예시")
    examples = [
        "LangChain과 RAG 경험 있는 AI 개발자가 필요합니다. FastAPI 백엔드도 가능해야 하고 즉시 투입 가능한 과장급 이상을 찾습니다.",
        "Python, SQL, Tableau 잘하는 데이터 분석가 구합니다. 3년 이상 경력자로 대시보드 개발 경험 있으면 좋겠어요.",
        "Kubernetes, MSA, Docker 경험 풍부한 시니어 백엔드 개발자 필요합니다. 팀 리딩 가능한 10년 이상 경력자요.",
        "React, TypeScript 전문 프론트엔드 개발자를 찾고 있어요. Next.js 경험 있으면 더 좋습니다.",
    ]
    for i, ex in enumerate(examples, 1):
        if st.button(f"예시 {i}", key=f"ex_{i}", use_container_width=True):
            st.session_state.query_input = ex
            st.rerun()

    st.markdown("---")
    st.markdown("### 🕘 검색 히스토리")
    if st.session_state.history:
        for idx, h in enumerate(reversed(st.session_state.history[-6:])):
            with st.expander(f"**{h['time']}** {h['query'][:22]}…"):
                st.caption(f"추천 {len(h['candidates'])}명")
                if st.button("다시 보기", key=f"hist_{idx}"):
                    st.session_state.last_report = h["report"]
                    st.rerun()
    else:
        st.caption("검색 기록이 없습니다.")


# ── 메인 헤더 ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>🎯 스테파니 Talent</h1>
  <p>적재적소적기(適材適所適期) — AI Agent가 업무에 딱 맞는 인재를 찾아드립니다</p>
</div>
""", unsafe_allow_html=True)


# ── 검색 입력 ─────────────────────────────────────────────────────────────────
st.markdown("### 💬 업무 요건 입력")
query = st.text_area(
    label="query",
    placeholder="예) Python과 LangChain 경험 있는 AI 개발자가 필요합니다. RAG 시스템 구축 경험이 있고 즉시 투입 가능한 분을 찾습니다.",
    height=110,
    value=st.session_state.query_input,
    label_visibility="collapsed",
)

col_btn, col_info = st.columns([2, 3])
with col_btn:
    search_btn = st.button("🔍 인력 추천 받기", type="primary", use_container_width=True)
with col_info:
    st.caption(f"추천 인원 {top_k}명 | {'투입 가능 인력만' if require_avail else '전체 인력'}")


# ── 추천 실행 ─────────────────────────────────────────────────────────────────
if search_btn:
    if not query.strip():
        st.warning("업무 요건을 입력해주세요.")
    else:
        with st.spinner("🤖 AI Agent가 분석 중입니다… (약 20~40초 소요)"):
            try:
                resp = requests.post(
                    f"{API_BASE}/recommend",
                    json={"query": query, "top_k": top_k, "require_availability": require_avail},
                    timeout=180,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.last_report  = data
                    st.session_state.query_input  = ""
                    st.session_state.history.append({
                        "time":       datetime.now().strftime("%H:%M"),
                        "query":      query,
                        "candidates": data.get("top_candidates", []),
                        "report":     data,
                    })
                    st.rerun()
                else:
                    try:
                        detail = resp.json().get("detail", resp.text)
                    except Exception:
                        detail = resp.text
                    st.error(f"API 오류 ({resp.status_code}): {detail}")

            except requests.exceptions.ConnectionError:
                st.error(
                    "⚠️ API 서버에 연결할 수 없습니다.\n\n"
                    "터미널에서 먼저 실행해주세요:\n"
                    "```\nuvicorn app.main:app --reload\n```"
                )
            except requests.exceptions.Timeout:
                st.error("⏱️ 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.")
            except Exception as e:
                st.error(f"오류 발생: {e}")


# ── 결과 출력 ─────────────────────────────────────────────────────────────────
data = st.session_state.get("last_report")
if not data:
    st.stop()

candidates = data.get("top_candidates", [])
report_md  = data.get("narrative_report", "")
total      = data.get("total_candidates_reviewed", 0)
q_summary  = data.get("query_summary", "")

st.markdown("---")

# 요약 메트릭
m1, m2, m3, m4 = st.columns(4)
m1.metric("검토한 후보 인원",  f"{total}명")
m2.metric("최종 추천 인원",   f"{len(candidates)}명")
m3.metric("최고 적합도",      f"{candidates[0]['total_score']:.0f}점" if candidates else "-")
m4.metric("즉시 투입 가능",   f"{sum(1 for c in candidates if c.get('availability'))}명")

st.markdown(
    f"<p style='color:#64748B;font-size:0.9rem;'>📋 분석된 요건: <strong>{q_summary}</strong></p>",
    unsafe_allow_html=True,
)

tab_card, tab_report = st.tabs(["👥 추천 인력 카드", "📄 AI 분석 보고서"])

# ── 탭 1: 추천 카드 ───────────────────────────────────────────────────────────
with tab_card:
    for i, c in enumerate(candidates):
        rank_emoji, card_cls, _ = rank_meta(i)
        avail      = c.get("availability", False)
        avail_from = c.get("available_from", "")
        avail_html = (
            '<span class="badge-avail">✅ 즉시 투입 가능</span>' if avail
            else f'<span class="badge-unavail">⏳ {avail_from} 가능</span>'
        )

        st.markdown(f'<div class="card {card_cls}">', unsafe_allow_html=True)

        col_r, col_info2, col_s = st.columns([1, 7, 2])
        with col_r:
            st.markdown(f'<div class="badge-rank">{rank_emoji}</div>', unsafe_allow_html=True)
        with col_info2:
            st.markdown(
                f"**{c['name']}** &nbsp;|&nbsp; {c['department']} &nbsp;|&nbsp; "
                f"{c['position']} &nbsp;|&nbsp; 경력 {c.get('years_exp', 0)}년 &nbsp; {avail_html}",
                unsafe_allow_html=True,
            )
            skills_html = skill_tags_html(c.get("skills", []))
            if skills_html:
                st.markdown(skills_html, unsafe_allow_html=True)
        with col_s:
            st.markdown(
                f'<div style="text-align:right">'
                f'<span class="badge-score">{c.get("total_score", 0):.0f}점</span></div>',
                unsafe_allow_html=True,
            )

        with st.expander("📊 평가 상세 보기"):
            sb1, sb2, sb3, sb4 = st.columns(4)
            score_items = [
                (sb1, "기술 일치도",    c.get("skill_score", 0),       40),
                (sb2, "경력 적합도",    c.get("experience_score", 0),  30),
                (sb3, "프로젝트 유사성", c.get("project_score", 0),    20),
                (sb4, "가용성",         c.get("availability_score", 0), 10),
            ]
            for col, label, val, max_val in score_items:
                with col:
                    st.markdown(f'<div class="section-label">{label}</div>', unsafe_allow_html=True)
                    st.markdown(score_bar_html(val, max_val), unsafe_allow_html=True)

            st.markdown('<hr class="divider">', unsafe_allow_html=True)
            ca, cb = st.columns(2)
            with ca:
                st.markdown("**✅ 주요 강점**")
                for s in c.get("strengths", []):
                    st.markdown(f"- {s}")
            with cb:
                st.markdown("**⚠️ 주의사항**")
                concerns = c.get("concerns", [])
                for cn in (concerns if concerns else ["특이 사항 없음"]):
                    st.markdown(f"- {cn}")

            st.markdown('<hr class="divider">', unsafe_allow_html=True)
            st.markdown("**💬 평가 근거**")
            st.info(c.get("reasoning", ""))

        st.markdown('</div>', unsafe_allow_html=True)

# ── 탭 2: AI 보고서 ───────────────────────────────────────────────────────────
with tab_report:
    if report_md:
        st.markdown(report_md)
    else:
        st.info("보고서가 없습니다.")

    col_dl1, col_dl2, _ = st.columns([1, 1, 3])
    with col_dl1:
        st.download_button(
            "📥 보고서 (MD)",
            data=report_md.encode("utf-8"),
            file_name=f"talent_report_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
            mime="text/markdown",
        )
    with col_dl2:
        st.download_button(
            "📥 전체 결과 (JSON)",
            data=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name=f"talent_result_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            mime="application/json",
        )
