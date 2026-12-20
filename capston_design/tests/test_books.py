import pytest
import requests

import books


class FakeResponse:
    def __init__(self, documents, status=200):
        self.documents, self.status_code = documents, status

    def json(self):
        return {"documents": self.documents}

    def raise_for_status(self):
        if self.status_code != 200:
            raise requests.HTTPError(str(self.status_code))


def doc(title, author, isbn="8900000000 9788900000001"):
    return {"title": title, "authors": [author], "isbn": isbn, "url": "u", "thumbnail": "t", "publisher": "p"}


def kakao(monkeypatch, *documents, status=200):
    monkeypatch.setattr(books.requests, "get", lambda *a, **k: FakeResponse(list(documents), status))


def test_finds_book_by_title_and_author(monkeypatch):
    kakao(monkeypatch, doc("데미안", "헤르만 헤세"))
    book = books.find_book("데미안", "헤르만 헤세")
    assert (book["title"], book["isbn"]) == ("데미안", "9788900000001")


def test_rejects_other_author_or_title(monkeypatch):
    kakao(monkeypatch, doc("데미안", "다른 사람"), doc("싯다르타", "헤르만 헤세"))
    assert books.find_book("데미안", "헤르만 헤세") is None


def test_allows_subtitle_but_prefers_shorter_title(monkeypatch):
    kakao(monkeypatch, doc("월든 숲속의 생활", "헨리 데이비드 소로", "1"), doc("월든(양장)", "헨리 데이비드 소로", "2"))
    assert books.find_book("월든", "헨리 데이비드 소로")["isbn"] == "2"
    kakao(monkeypatch, doc("월든 숲속의 생활", "헨리 데이비드 소로", "1"))
    assert books.find_book("월든", "헨리 데이비드 소로")["isbn"] == "1"


def test_skips_documents_without_isbn_and_blank_candidates(monkeypatch):
    kakao(monkeypatch, doc("데미안", "헤르만 헤세", ""))
    assert books.find_book("데미안", "헤르만 헤세") is None
    assert books.find_book("데미안", "") is None
    assert books.find_book("", "헤르만 헤세") is None


def test_api_failure_raises(monkeypatch):
    kakao(monkeypatch, status=500)
    with pytest.raises(requests.HTTPError):
        books.find_book("데미안", "헤르만 헤세")


def test_accepts_different_spelling_of_foreign_author(monkeypatch):
    kakao(monkeypatch, doc("죄와 벌", "표도르 미하일로비치 도스토예프스키"))
    assert books.find_book("죄와 벌", "표도르 도스토옙스키")
    kakao(monkeypatch, doc("달과 6펜스", "서머싯 몸"))
    assert books.find_book("달과 6펜스", "윌리엄 서머셋 몸")
    kakao(monkeypatch, doc("자기 앞의 생", "에밀 아자르"))
    assert books.find_book("자기 앞의 생", "에리히 프롬") is None
    kakao(monkeypatch, doc("어떤 책", "이수연"))
    assert books.find_book("어떤 책", "이수민") is None


def test_prefers_original_over_commentary_and_ignores_volume_number(monkeypatch):
    kakao(monkeypatch, doc("백년의 고독(e시대의 절대문학 17)(양장본)", "가브리엘 마르케스", "1"), doc("백년의 고독 1", "가브리엘 마르케스", "2"))
    assert books.find_book("백년의 고독", "가브리엘 마르케스")["isbn"] == "2"
    assert books.same_title("백년의 고독 1", "백년의 고독 2")
    assert not books.same_title("1984", "2666")
