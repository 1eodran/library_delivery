"""카카오 책 검색 API로 ISBN의 책 정보를 가져온다."""
import os

import requests

KAKAO_REST_API_KEY = os.environ['KAKAO_REST_API_KEY']

book_info_cache = {}  # 게시판·랭킹에서 같은 책을 반복 조회하지 않도록 성공한 결과만 저장


def get_book_info(isbn):
    """책 정보 dict(title, link, image, author, publisher, isbn). 못 찾으면 None."""
    if isbn in book_info_cache:
        return book_info_cache[isbn]
    url = "https://dapi.kakao.com/v3/search/book"
    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    params = {"query": isbn, "target": "isbn"}
    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        documents = response.json().get("documents")
        if documents:
            data = documents[0]
            book_info_cache[isbn] = {
                "title": data.get("title"),
                "link": data.get("url"),
                "image": data.get("thumbnail"),
                "author": ", ".join(data.get("authors", [])),
                "publisher": data.get("publisher"),
                "isbn": data.get("isbn", "").split()[-1],  # "10자리 13자리" 중 13자리
            }
            return book_info_cache[isbn]
    else:
        print(f"카카오 API 요청 실패: {response.status_code}")
    return None
