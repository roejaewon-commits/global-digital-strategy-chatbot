# app.py
import os
import json
import datetime as dt

import pandas as pd
import streamlit as st
from openai import OpenAI


# =========================
# 0) 기본 설정
# =========================
APP_TITLE = "글로벌 디지털 해외진출 전환 챗봇 (MVP)"
APP_SUB = "Phase 기반 질문 → 입력 요약(표) → 맞춤형 전략 보고서 생성(웹 문서)"

st.set_page_config(page_title=APP_TITLE, layout="wide")


# =========================
# 1) 세션 상태 초기화
# =========================
def ensure_session():
    if "phase" not in st.session_state:
        st.session_state.phase = 0
    if "answers" not in st.session_state:
        st.session_state.answers = {}
    if "report" not in st.session_state:
        st.session_state.report = None


ensure_session()


# =========================
# 2) API 키 로딩 (요청사항: 기존 방식 그대로 - st.secrets 사용)
# =========================
def get_openai_client() -> OpenAI:
    if "OPENAI_API_KEY" not in st.secrets:
        st.error("❌ `.streamlit/secrets.toml`에 OPENAI_API_KEY가 설정되지 않았습니다.")
        st.info(
            "예시) 프로젝트 폴더에 아래 파일을 생성하세요.\n\n"
            "`global-digital-chatbot-demo/.streamlit/secrets.toml`\n\n"
            'OPENAI_API_KEY = "sk-..."'
        )
        st.stop()
    return OpenAI(api_key=st.secrets["OPENAI_API_KEY"])


# =========================
# 3) 한글 라벨/표 렌더링
# =========================
K_LABELS = {
    "company": "기업명",
    "date": "작성일",
    "product": "주력 제품/서비스",
    "target_country": "우선 공략 국가",
    "target_customer": "타깃 고객(산업/직무/규모)",
    "goal": "3개월 파일럿 목표",
    "offline_ratio": "오프라인 비중(%)",
    "sales_cycle": "세일즈 사이클(주)",
    "current_channels": "현재 디지털 채널",
    "crm_status": "리드/CRM 관리 방식",
    "value_prop": "가치제안(한 문장)",
    "competitors": "경쟁사/대체재",
    "differentiators": "차별화 요소(최대 3개)",
    "proof": "신뢰 근거(인증/사례/수치)",
    "assets": "활용 가능한 디지털 자산",
    "offer": "리드 오퍼(자료/상담/샘플 등)",
    "landing": "랜딩/홈페이지 URL",
    "languages": "필요 언어",
    "budget": "파일럿 예산",
    "kpi": "핵심 KPI",
    "lead_target": "월 리드 목표(건)",
    "risks": "주요 리스크(최대 2개)",
}

ORDERED_KEYS = [
    "company",
    "date",
    "product",
    "target_country",
    "target_customer",
    "goal",
    "offline_ratio",
    "sales_cycle",
    "current_channels",
    "crm_status",
    "value_prop",
    "competitors",
    "differentiators",
    "proof",
    "assets",
    "offer",
    "landing",
    "languages",
    "budget",
    "kpi",
    "lead_target",
    "risks",
]


def render_answers_table(answers: dict):
    rows = []
    for k in ORDERED_KEYS:
        v = answers.get(k, "")
        rows.append({"항목": K_LABELS.get(k, k), "입력값": v})
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)


# =========================
# 4) Phase 질문 설계
# =========================
PHASES = [
    {
        "title": "Phase 1: 기업·제품·목표",
        "desc": "디지털 전환 해외진출의 출발점(제품/고객/목표)을 확정합니다.",
        "questions": [
            {"key": "product", "label": "주력 제품/서비스는 무엇인가요? (한 문장)", "type": "text"},
            {"key": "target_country", "label": "우선 공략 국가(1~2개)는 어디인가요?", "type": "text"},
            {
                "key": "target_customer",
                "label": "해당 국가에서 타깃 고객(산업/직무/규모)은 누구인가요?",
                "type": "text",
            },
            {"key": "goal", "label": "이번 3개월 파일럿의 최우선 목표는? (예: 리드 30건, 견적 10건)", "type": "text"},
        ],
    },
    {
        "title": "Phase 2: 오프라인 → 디지털 전환 현황",
        "desc": "현재 해외영업 방식과 디지털 전환 여건을 점검합니다.",
        "questions": [
            {"key": "offline_ratio", "label": "해외영업/마케팅에서 오프라인(출장/전시회) 비중은 대략 몇 %인가요?", "type": "number", "min": 0, "max": 100, "step": 5},
            {"key": "sales_cycle", "label": "현재 해외 세일즈 사이클(문의→계약) 평균은 몇 주인가요?", "type": "number", "min": 1, "max": 52, "step": 1},
            {"key": "current_channels", "label": "현재 사용 중인 디지털 채널(웹/SEO/링크드인/유튜브/전시 DB 등)은?", "type": "text"},
            {"key": "crm_status", "label": "리드 관리 방식(CRM/엑셀/담당자 기억 등)을 적어주세요.", "type": "text"},
        ],
    },
    {
        "title": "Phase 3: 경쟁우위·포지셔닝",
        "desc": "가격/성능/서비스/납기/인증 등 차별요인을 문장으로 고정합니다.",
        "questions": [
            {"key": "value_prop", "label": "고객이 '구매해야 하는 이유'를 한 문장으로 적어주세요.", "type": "text"},
            {"key": "competitors", "label": "주요 경쟁사/대체재(가능하면 2~3개)", "type": "text"},
            {"key": "differentiators", "label": "경쟁 대비 강점(최대 3개)을 쉼표로 구분해 적어주세요.", "type": "text"},
            {"key": "proof", "label": "신뢰 근거(레퍼런스/인증/수치/사례)가 있나요?", "type": "text"},
        ],
    },
    {
        "title": "Phase 4: 디지털 자산·콘텐츠·퍼널",
        "desc": "‘광고/콘텐츠/랜딩/리드자산’ 퍼널을 설계합니다.",
        "questions": [
            {"key": "assets", "label": "지금 당장 활용 가능한 자산(카탈로그, 매뉴얼, 영상, 기술자료 등)은?", "type": "text"},
            {"key": "offer", "label": "리드 확보용 제안(예: 샘플/견적/상담/자료다운/웨비나)은 무엇이 좋나요?", "type": "text"},
            {"key": "landing", "label": "랜딩페이지/홈페이지가 있나요? (URL 또는 없음)", "type": "text"},
            {"key": "languages", "label": "필요 언어(영/베/태 등)는 무엇인가요?", "type": "text"},
        ],
    },
    {
        "title": "Phase 5: 실행계획·KPI·예산",
        "desc": "실행 로드맵/예산/지표를 확정하고 리스크를 정리합니다.",
        "questions": [
            {"key": "budget", "label": "파일럿 디지털 마케팅 예산(월 또는 3개월 총액)은?", "type": "text"},
            {"key": "kpi", "label": "핵심 KPI 3개를 적어주세요 (예: 리드/전환율/CPA)", "type": "text"},
            {"key": "lead_target", "label": "월간 리드(문의) 목표 수치는? (숫자)", "type": "number", "min": 0, "max": 100000, "step": 1},
            {"key": "risks", "label": "가장 우려되는 리스크(최대 2개)는?", "type": "text"},
        ],
    },
]


# =========================
# 5) 완료 체크
# =========================
REQUIRED_KEYS = [
    "company",
    "date",
    "product",
    "target_country",
    "target_customer",
    "goal",
    "offline_ratio",
    "sales_cycle",
    "current_channels",
    "crm_status",
    "value_prop",
    "competitors",
    "differentiators",
    "proof",
    "assets",
    "offer",
    "landing",
    "languages",
    "budget",
    "kpi",
    "lead_target",
    "risks",
]


def is_all_done(answers: dict) -> bool:
    for k in REQUIRED_KEYS:
        v = answers.get(k, None)
        if v is None:
            return False
        # 숫자형 0은 허용
        if isinstance(v, str) and not v.strip():
            return False
    return True


# =========================
# 6) 보고서 생성(OpenAI) - 웹 문서 출력용
# =========================
def build_report_with_openai(client: OpenAI, company: str, date_iso: str, answers: dict) -> str:
    system = (
        "당신은 경영지도사이자 글로벌 디지털 마케팅/해외진출 전환(오프라인→디지털) 전문 컨설턴트입니다. "
        "사용자는 오프라인 중심 해외진출을 디지털 마케팅 기반으로 전환하려는 중소기업입니다. "
        "출력은 반드시 한국어 마크다운 보고서로 작성하세요."
    )

    user_prompt = f"""
[문서 메타]
- 기업명: {company}
- 작성일: {date_iso}

[입력 데이터]
{json.dumps(answers, ensure_ascii=False, indent=2)}

[작성 지시]
아래 구조를 반드시 지켜서 '실무형 컨설팅 보고서'를 작성하세요.
각 섹션은 짧고 명확한 문장 + 실행 체크리스트로 구성합니다.
가능한 한 숫자/지표/기한(90일) 중심으로 작성합니다.

# 1. 핵심 요약(Executive Summary)
- 3줄 요약
- 이번 90일의 핵심 목표(리드/전환/CPA 등)

# 2. 현황 진단(오프라인→디지털 전환 관점)
- 현재 상태 진단
- 병목 요인 3가지
- 즉시 개선 포인트 3가지

# 3. 목표 시장·타깃·포지셔닝
- 우선 공략 국가/타깃 고객
- 가치제안(한 문장)
- 경쟁구도와 차별화 포인트(3개)

# 4. 디지털 퍼널 설계(채널→콘텐츠→랜딩→오퍼→리드관리)
- 추천 퍼널(도식처럼 글로 표현)
- 채널 우선순위 TOP3 및 이유
- 랜딩/오퍼 설계(자료다운/상담 등)
- 리드 관리 프로세스(CRM/엑셀 포함 현실적 방안)

# 5. 4주 콘텐츠/캠페인 실행안(초안)
- 주차별(1~4주) 해야 할 일
- 콘텐츠 주제 6개(제목 형태)
- 광고/리타겟팅 운영 포인트

# 6. KPI·측정·대시보드(실행 가능하게)
- KPI 정의(리드/전환/CPA 등)
- 주간 점검 루틴(누가/언제/무엇을)

# 7. 리스크·대응전략
- 입력된 리스크를 반영해 대응 전략 제시

# 8. 90일 로드맵(주차 단위)
- 0~2주 / 3~6주 / 7~12주 로 나눠 제시

# 9. 다음 액션(오늘 당장 할 일 5개)
- 체크박스 형태로 제시

[추가 조건]
- 내용은 과장하지 말고 실행 가능한 수준으로.
- '없음'으로 입력된 항목이 있으면, 그것을 전제로 현실적인 대안을 제시할 것.
"""

    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
    )
    return resp.choices[0].message.content.strip()


# =========================
# 7) UI
# =========================
st.title(APP_TITLE)
st.caption(APP_SUB)

# 상단 메타(기업명/작성일)
col1, col2 = st.columns([2, 1])
with col1:
    company = st.text_input("기업명", value=st.session_state.answers.get("company", ""))
with col2:
    picked_date = st.date_input("작성일", value=dt.date.today())

date_iso = picked_date.isoformat() if hasattr(picked_date, "isoformat") else dt.date.today().isoformat()

st.session_state.answers["company"] = company
st.session_state.answers["date"] = date_iso

# 진행바
total = len(PHASES)
phase = st.session_state.phase

st.subheader(PHASES[phase]["title"])
st.write(PHASES[phase]["desc"])
st.progress((phase + 1) / total)

# Phase 입력 폼
with st.form(key=f"phase_form_{phase}", clear_on_submit=False):
    for q in PHASES[phase]["questions"]:
        k = q["key"]
        label = q["label"]
        t = q["type"]
        current_val = st.session_state.answers.get(k)

        if t == "text":
            st.session_state.answers[k] = st.text_input(label, value=current_val or "")
        elif t == "number":
            # 기존 값이 숫자면 그 값으로, 아니면 min으로
            default_val = current_val if isinstance(current_val, (int, float)) else q.get("min", 0)
            st.session_state.answers[k] = st.number_input(
                label,
                min_value=q.get("min", 0),
                max_value=q.get("max", 1000000),
                step=q.get("step", 1),
                value=int(default_val),
            )

    c_prev, c_next, c_spacer = st.columns([1, 1, 2])
    prev_clicked = c_prev.form_submit_button("이전")
    next_clicked = c_next.form_submit_button("다음")

    if prev_clicked:
        st.session_state.phase = max(0, st.session_state.phase - 1)
        st.rerun()

    if next_clicked:
        st.session_state.phase = min(total - 1, st.session_state.phase + 1)
        st.rerun()

st.divider()

# 입력 요약(표)
st.subheader("현재 입력 요약")
render_answers_table(st.session_state.answers)

# 완료 상태/버튼
done = is_all_done(st.session_state.answers)
is_last = (st.session_state.phase == total - 1)
gen_disabled = (not is_last) or (not company.strip()) or (not done)

st.subheader("결과 생성")
if done:
    st.success("✅ 작성완료: 모든 항목이 입력되었습니다. 이제 맞춤형 전략 보고서를 생성할 수 있습니다.")
else:
    st.info("ℹ️ 아직 입력이 완료되지 않았습니다. 모든 항목을 채우면 '작성완료'가 표시됩니다.")

if st.button("🧾 맞춤형 전략 보고서 생성", disabled=gen_disabled):
    client = get_openai_client()
    with st.spinner("⏳ 맞춤형 전략 생성중입니다… (약 10~30초)"):
        report_md = build_report_with_openai(
            client=client,
            company=company.strip(),
            date_iso=date_iso,
            answers=st.session_state.answers,
        )
        st.session_state.report = report_md
    st.success("✅ 보고서 생성 완료!")

# 보고서 출력
if st.session_state.report:
    st.divider()
    st.subheader("📄 생성된 맞춤형 전략 보고서")
    st.markdown(st.session_state.report)

    st.download_button(
        label="⬇️ 보고서 다운로드(Markdown)",
        data=st.session_state.report.encode("utf-8"),
        file_name=f"{company or 'company'}_strategy_report_{date_iso}.md",
        mime="text/markdown",
    )

st.caption("⚠️ 주의: OpenAI API 호출은 사용량(토큰)에 따라 비용이 발생할 수 있습니다. Usage limits(월 한도) 설정을 권장합니다.")
