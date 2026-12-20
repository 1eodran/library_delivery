# 월간 리캡 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 끝난 달의 독서 기록을 카드 6장으로 돌아보고 AI가 다음 책 한 권을 추천한다.

**Architecture:** `recap.py`가 DB 숫자, AI 호출, 책 확인, 저장을 맡고 `routes/recap.py`는 주소만 잇는다. 화면은 껍데기를 먼저 열고 `POST /api/recap`으로 내용을 받는다.

**Tech Stack:** Flask, SQLAlchemy, requests, Groq API, pytest(SQLite 메모리 DB)

**Spec:** `docs/superpowers/specs/2026-12-21-monthly-recap-design.md`

## Global Constraints

- 새 패키지를 서버에 추가하지 않는다(Groq도 `requests`로 호출).
- 이름과 아이디는 AI에 보내지 않는다.
- 커밋과 PR에 Claude 기여자 표시를 넣지 않는다.

## Review Focus

- 리캡을 만든 뒤 대표 기록을 삭제: 삭제한 문구가 리캡에 남지 않아야 한다(기록 번호만 저장).
- 같은 달을 동시에 두 번 열기: 오류 없이 먼저 저장된 리캡을 보여 준다.
- AI가 범위를 벗어난 기록 번호를 줌: 4번 카드만 뺀다.
- 다른 판본으로 이미 읽은 책: ISBN이 달라도 제목이 같으면 추천하지 않는다.
- 아직 안 끝난 달이나 잘못된 달: 400 오류.

### Task 1: 카카오 제목·저자 검색

**Files:** Modify `capston_design/books.py`, Test `capston_design/tests/test_books.py`

**Produces:** `find_book(title: str, author: str) -> dict | None` (`get_book_info`와 같은 dict, API 실패는 예외), `same_title(a: str, b: str) -> bool`

- [ ] 테스트: 제목과 저자가 맞으면 책 반환, 저자가 다르면 None, 부제가 붙은 제목도 일치, 정확한 제목을 먼저 선택, HTTP 오류는 예외
- [ ] 구현 후 `pytest tests/test_books.py` 통과, 커밋

### Task 2: 숫자 계산과 저장

**Files:** Modify `models.py`, `쿼리.sql`; Create `recap.py`, Test `tests/test_recap.py`, `tests/conftest.py`

**Produces:** `MonthlyRecap(user_id, month 'YYYY-MM', data JSON)`, `parse_month(text) -> datetime | None`(끝난 달만), `month_stats(user_id, start, end) -> dict`, `recap_months(user_id) -> list[str]`

- [ ] 테스트: 다른 달과 다른 사람의 기록은 세지 않음, 자주 간 도서관과 순위, 안 끝난 달은 None
- [ ] 구현, 테스트 통과, 커밋

### Task 3: AI와 추천책

**Files:** Modify `recap.py`, `.env.example`, Test `tests/test_recap.py`

**Produces:** `ask_ai(records, read_titles, previous_theme, model=MODEL) -> dict`, `pick_book(candidates, read_books) -> dict | None`, `get_recap(user_id, start) -> dict`

- [ ] 테스트: 없는 책과 읽은 책 건너뛰기, 3개 미만이면 AI를 부르지 않음, AI 실패는 저장 안 함, 두 번째 조회는 AI를 부르지 않음, 이름·아이디가 요청에 없음, Review Focus 앞의 네 항목
- [ ] 구현, 테스트 통과, 커밋

### Task 4: 주소와 화면

**Files:** Create `routes/recap.py`, `templates/recap.html`; Modify `routes/__init__.py`, `routes/rank.py`, `templates/profile.html`

**Produces:** `GET /recap?month=YYYY-MM`, `POST /api/recap {user_id, month}`

- [ ] 테스트: 안 끝난 달 400, 없는 사용자 401, 정상 응답 모양
- [ ] 구현 후 실제 화면을 휴대폰 크기로 확인, 커밋

### Task 5: 모델 비교와 README

- [ ] 리캡 5개로 두 모델의 없는 책 비율과 응답 시간을 재고 `MODEL` 결정
- [ ] README에 v3 기능, API, 측정값 추가, 커밋
