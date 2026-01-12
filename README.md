# 글로벌 디지털 해외진출 전환 챗봇 (데모)

이 프로젝트는 'Phase 기반 질문 → 슬라이드 JSON 생성 → PPTX 출력'까지 동작하는 MVP 데모입니다.

## 1) 설치
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2) 실행 (API 키 없이도 실행 가능)
```bash
streamlit run app.py
```
- API 키가 없으면 데모 문구(Mock)로 19p 슬라이드 JSON이 생성됩니다.

## 3) OpenAI API를 연결하려면(선택)
환경변수 `OPENAI_API_KEY`를 설정하세요.
```bash
export OPENAI_API_KEY="YOUR_KEY"
streamlit run app.py
```

## 4) 산출물
- 화면에서 '전략 덱 생성' → 'PPTX 생성' → 다운로드

## 참고
- 프로덕션에서는 `ppt_gen.py`를 템플릿 기반(브랜드 PPTX)으로 교체하는 것을 권장합니다.
