# 배달도서관

도서관 방문과 독서 기록을 포인트·랭킹으로 연결하는 웹 서비스 (2025-1 캡스톤 디자인)

## 주요 기능

- 바코드/ISBN으로 책 정보 조회 (네이버 도서 API)
- 도서관 방문 인증 및 혼잡도 확인
- 독서 기록 게시판 (작성·수정·삭제, 좋아요)
- 도서관별 포인트 랭킹
- 창원시 도서관 검색 (웹 크롤링)
- 카카오맵 기반 도서관 지도

## 폴더 구성

```
capston_design/    Flask 앱 (app.py, templates, static, 쿼리.sql)
presentations/     발표자료, 졸업논문, 시연영상
```

## 실행 방법

1. 사전 설치: Python 3.9, MySQL, [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki) (`C:\Program Files\Tesseract-OCR`), Chrome
2. 패키지 설치

   ```
   cd capston_design
   pip install -r requirements.txt
   ```

3. MySQL에 데이터베이스를 만들고 `쿼리.sql` 실행
4. `.env.example`을 `.env`로 복사한 뒤 DB 계정·이름과 네이버 API 키 입력
5. 실행

   ```
   python app.py
   ```

   http://localhost:5500 접속
