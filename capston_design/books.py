"""카카오 책 검색 API로 책 정보를 가져온다 (ISBN 또는 제목·저자)."""
import os
import re
from difflib import SequenceMatcher

import requests

KAKAO_REST_API_KEY = os.environ['KAKAO_REST_API_KEY']
SEARCH_URL = "https://dapi.kakao.com/v3/search/book"

book_info_cache = {}  # 게시판·랭킹에서 같은 책을 반복 조회하지 않도록 성공한 결과만 저장


def to_book_info(data):
    return {
        "title": data.get("title"),
        "link": data.get("url"),
        "image": data.get("thumbnail"),
        "author": ", ".join(data.get("authors", [])),
        "publisher": data.get("publisher"),
        "isbn": data.get("isbn", "").split()[-1],  # "10자리 13자리" 중 13자리
    }


def get_book_info(isbn):
    """책 정보 dict(title, link, image, author, publisher, isbn). 못 찾으면 None."""
    if isbn in book_info_cache:
        return book_info_cache[isbn]
    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    params = {"query": isbn, "target": "isbn"}
    response = requests.get(SEARCH_URL, headers=headers, params=params)

    if response.status_code == 200:
        documents = response.json().get("documents")
        if documents:
            book_info_cache[isbn] = to_book_info(documents[0])
            return book_info_cache[isbn]
    else:
        print(f"카카오 API 요청 실패: {response.status_code}")
    return None


# ---------- 제목·저자로 찾기 (AI가 추천한 책이 실제로 있는지 확인) ----------

def _letters(text):
    """띄어쓰기와 기호를 뺀 글자만"""
    return re.sub(r"[\W_]+", "", text).lower()


def _main_title(title):
    """부제, 괄호, 권 번호를 뺀 제목: '월든(양장)' → '월든', '백년의 고독 1' → '백년의고독'"""
    main = re.split(r"[(\[:]| - ", title)[0].strip()
    return _letters(re.sub(r"\s\d+$", "", main)) or _letters(title)


def same_title(a, b):
    return _main_title(a) == _main_title(b)


def _same_author(a, b):
    """외국 이름은 표기가 여러 가지라(도스토옙스키·도스토예프스키) 성이 비슷하면 같은 사람으로 본다."""
    x, y = _letters(a), _letters(b)
    if not x or not y:
        return False
    if x in y or y in x:
        return True
    a, b = a.split(), b.split()
    return len(a) > 1 and len(b) > 1 and SequenceMatcher(None, _letters(a[-1]), _letters(b[-1])).ratio() >= 0.6


def find_book(title, author):
    """제목과 저자가 모두 맞는 책 정보 dict. 없으면 None, 카카오 오류는 예외."""
    wanted_title = _main_title(title)
    if not wanted_title:
        return None
    response = requests.get(SEARCH_URL, headers={"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"},
                            params={"query": title, "target": "title", "size": 30}, timeout=10)
    response.raise_for_status()
    matches = [d for d in response.json()["documents"]
               if d.get("isbn", "").strip()
               and _main_title(d["title"]).startswith(wanted_title)
               and any(_same_author(a, author) for a in d.get("authors", []))]
    # 제목이 가장 짧은 것: 해설서나 특별판에는 덧붙은 말이 많다
    return to_book_info(min(matches, key=lambda d: len(_letters(d["title"])))) if matches else None
