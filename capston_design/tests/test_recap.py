import json
from datetime import datetime

import pytest

import models as m
import recap

NOV, DEC = datetime(2025, 11, 1), datetime(2025, 12, 1)
AI = {"theme": "시작을 고르는 사람", "description": "설명", "change": "", "record_no": 2,
      "books": [{"title": "없는 책", "author": "아무개", "reason": "a"}, {"title": "새 책", "author": "작가", "reason": "b"}]}


def add_record(user_id=1, day=5, month=11, isbn="111", highlight="문구"):
    record = m.UserRecord(user_id=user_id, library_id=1, isbn=isbn, highlight=highlight, memo="메모", visit_date=datetime(2025, month, day))
    m.db.session.add(record)
    m.db.session.commit()
    return record


def add_visit(user_id=1, library_id=1, day=5, month=11, points=50):
    at = datetime(2025, month, day)
    m.db.session.add(m.LibraryVisit(user_id=user_id, library_id=library_id, visited_at=at))
    m.db.session.add(m.PointEvent(user_id=user_id, library_id=library_id, kind="visit", points=points, label="방문", created_at=at))
    m.db.session.commit()


@pytest.fixture
def fake(monkeypatch):
    """카카오와 AI를 가짜로 바꾼다. fake.calls로 AI 호출 횟수를 센다."""
    class Fake:
        calls, answer = [], AI
    monkeypatch.setattr(recap, "get_book_info", lambda isbn: {"title": f"읽은 책 {isbn}", "author": "저자", "isbn": isbn})
    monkeypatch.setattr(recap, "find_book", lambda title, author: None if title == "없는 책" else
                        {"title": title, "author": author, "isbn": "999", "image": "i", "link": "l", "publisher": "p"})

    def ask_ai(*args, **kwargs):
        Fake.calls.append(args)
        if isinstance(Fake.answer, Exception):
            raise Fake.answer
        return Fake.answer
    Fake.calls = []
    monkeypatch.setattr(recap, "ask_ai", ask_ai)
    return Fake


# ---------- 달과 숫자 ----------

def test_parse_month_accepts_only_finished_months():
    today = datetime(2025, 12, 21)
    assert recap.parse_month("2025-11", today) == NOV
    for bad in ("2025-12", "2026-01", "2025-13", "abc", "", None):
        assert recap.parse_month(bad, today) is None


def test_stats_count_only_this_user_and_month(app):
    record = add_record()
    add_record(month=12, day=1)
    add_record(user_id=2)
    add_visit(library_id=1, day=1)
    add_visit(library_id=1, day=2)
    add_visit(library_id=2, day=3)
    add_visit(user_id=2, library_id=1, points=500)
    for at in (datetime(2025, 11, 6), datetime(2025, 12, 2)):
        m.db.session.add(m.LikesRecord(user_id=2 if at.month == 11 else 1, record_id=record.record_id, created_at=at))
    m.db.session.commit()
    assert recap.month_stats(1, NOV, DEC) == {
        "records": 1, "visits": 3, "likes": 1,
        "library": {"name": "성산도서관", "visits": 2, "rank": 2, "of": 2}}


def test_stats_without_visits(app):
    assert recap.month_stats(1, NOV, DEC) == {"records": 0, "visits": 0, "likes": 0, "library": None}


def test_recap_months_lists_finished_active_months(app):
    add_record(month=10)
    add_visit(month=11)
    add_record(month=12)
    assert recap.recap_months(1, datetime(2025, 12, 21)) == ["2025-11", "2025-10"]


# ---------- AI와 추천책 ----------

def test_recap_has_quote_from_db_and_verified_book(app, fake):
    for n in range(1, 4):
        add_record(day=n, isbn=str(n), highlight=f"문구{n}")
    data = recap.get_recap(1, NOV)
    assert data["status"] == "ok"
    assert data["theme"] == "시작을 고르는 사람"
    assert data["quote"]["highlight"] == "문구2"
    assert (data["book"]["title"], data["book"]["reason"]) == ("새 책", "b")
    recap.get_recap(1, NOV)
    assert len(fake.calls) == 1  # 두 번째는 저장된 리캡


def test_few_records_skip_ai(app, fake):
    add_record()
    data = recap.get_recap(1, NOV)
    assert data["status"] == "few" and data["stats"]["records"] == 1
    assert fake.calls == []


def test_ai_failure_is_not_saved(app, fake):
    for n in range(3):
        add_record(isbn=str(n))
    fake.answer = RuntimeError("AI 오류")
    data = recap.get_recap(1, NOV)
    assert data["status"] == "failed" and data["stats"]["records"] == 3
    assert m.MonthlyRecap.query.count() == 0
    fake.answer = AI
    assert recap.get_recap(1, NOV)["status"] == "ok"


def test_already_read_book_is_skipped_even_in_other_edition(app, fake):
    read = [{"title": "새 책(개정판)", "isbn": "other"}]
    assert recap.pick_book(AI["books"], read) is None
    assert recap.pick_book(AI["books"], [{"title": "x", "isbn": "999"}]) is None


def test_invalid_record_number_drops_quote_only(app, fake):
    for n in range(3):
        add_record(isbn=str(n))
    fake.answer = {**AI, "record_no": 9}
    data = recap.get_recap(1, NOV)
    assert data["quote"] is None and data["book"] and data["theme"]


def test_deleted_record_disappears_from_saved_recap(app, fake):
    records = [add_record(day=n, isbn=str(n)) for n in range(1, 4)]
    recap.get_recap(1, NOV)
    m.db.session.delete(records[1])
    m.db.session.commit()
    assert recap.get_recap(1, NOV)["quote"] is None


def test_second_open_at_the_same_time_uses_saved_recap(app, fake, monkeypatch):
    for n in range(3):
        add_record(isbn=str(n))

    def ask_while_other_request_saves(*args):
        with m.db.engine.begin() as conn:
            conn.execute(m.MonthlyRecap.__table__.insert().values(
                user_id=1, month="2025-11", data={"status": "ok", "theme": "먼저", "record_id": None, "book": None}))
        return AI
    monkeypatch.setattr(recap, "ask_ai", ask_while_other_request_saves)
    assert recap.get_recap(1, NOV)["theme"] == "먼저"


def test_previous_theme_is_passed(app, fake):
    for n in range(1, 4):
        add_record(month=10, day=n, isbn=str(n))
        add_record(month=11, day=n, isbn=str(n))
    recap.get_recap(1, datetime(2025, 10, 1))
    recap.get_recap(1, NOV)
    assert [call[2] for call in fake.calls] == [None, "시작을 고르는 사람"]


def test_ai_request_has_no_personal_info(monkeypatch):
    sent = {}

    class Response:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": json.dumps(AI)}}]}

    def post(url, **kwargs):
        sent.update(kwargs["json"])
        return Response()
    monkeypatch.setattr(recap.requests, "post", post)
    records = [{"title": "책", "author": "저자", "highlight": "문구", "memo": "메모", "user_id": 77, "username": "이름1"}]
    assert recap.ask_ai(records, ["책"], None) == AI
    body = json.dumps(sent, ensure_ascii=False)
    assert "문구" in body and "이름1" not in body and "77" not in body


def test_long_month_is_trimmed_for_token_limit(app, fake):
    records = [add_record(day=1 + n % 28, isbn=str(n), highlight="가" * 500) for n in range(70)]
    in_order = recap.month_records(1, NOV, DEC)
    fake.answer = {**AI, "record_no": recap.MAX_RECORDS}
    recap.get_recap(1, NOV)
    sent = fake.calls[0][0]
    assert len(sent) == recap.MAX_RECORDS and len(sent[0]["highlight"]) == recap.MAX_TEXT
    saved = m.MonthlyRecap.query.one().data
    assert saved["record_id"] == recap.sample_records(in_order)[-1].record_id  # 번호는 보낸 목록 기준
    assert len(records) == saved["stats"]["records"]  # 숫자는 줄이지 않음


@pytest.mark.parametrize("retry_after, calls", [("5", 2), ("3600", 1)])
def test_rate_limit_waits_once_only_when_short(monkeypatch, retry_after, calls):
    class Limited:
        status_code, headers = 429, {"retry-after": retry_after}
        def raise_for_status(self): raise recap.requests.HTTPError("429")

    posts, waits = [], []
    monkeypatch.setattr(recap.requests, "post", lambda *a, **k: posts.append(a) or Limited())
    monkeypatch.setattr(recap.time, "sleep", waits.append)
    with pytest.raises(recap.requests.HTTPError):
        recap.ask_ai([], [], None)
    assert len(posts) == calls and waits == [5.0] * (calls - 1)


# ---------- 주소 ----------

def test_api(app, fake):
    client = app.test_client()
    add_record()
    assert client.post("/api/recap", json={"user_id": 1, "month": "2999-01"}).status_code == 400
    assert client.post("/api/recap", json={"user_id": 99, "month": "2025-11"}).status_code == 401
    assert client.post("/api/recap", json={"user_id": None, "month": "2025-11"}).status_code == 401
    response = client.post("/api/recap", json={"user_id": "1", "month": "2025-11"})
    assert response.status_code == 200 and response.get_json()["status"] == "few"
    assert client.get("/recap?month=2025-11").status_code == 200
    assert client.get("/recap?month=2999-01").status_code == 302
