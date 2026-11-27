# 배달도서관 (Capstone Design)

창원시 공공도서관 15곳을 지도로 연결해, **도서관 방문 · 독서 기록 · 책 배달**을 포인트와 랭킹으로 이어 주는 모바일 웹 서비스입니다. (2025-1 캡스톤 디자인)

### 한눈에 보기

1. **도서관에 가서 인증하면** 포인트가 쌓이고, 내가 다니는 도서관 건물이 지도 위에서 자라요.
2. **읽은 책의 문구를 남기면** 다른 사람들이 그 문장을 보고 책을 읽고 싶어지게 만들어요. 바코드나 ISBN으로 책을 찾아 기록해요.
3. **도서관 책을 배달 앱처럼 주문하면** 집에서 받아 보고, 주문 상태와 반납일을 확인할 수 있어요.
4. **활동할수록** 티어가 오르고 배지를 모으며, 매달 도서관별 순위 경쟁이 새로 시작돼요.

## 화면

### 홈 · 독서 기록

| 홈 지도 | 독서 기록 목록 | 기록 상세 | 책 정보 확인 |
| :---: | :---: | :---: | :---: |
| <img src="docs/screenshots/home.png" width="165"> | <img src="docs/screenshots/board.png" width="165"> | <img src="docs/screenshots/record.png" width="165"> | <img src="docs/screenshots/bookinfo.png" width="165"> |
| 레벨별로 자라는 도서관 | 내 티어와 기록 모아 보기 | 인상 깊은 문구와 메모 | 바코드·ISBN으로 책 찾기 |

### 도서 배달

| 책 찾기 · 담기 | 대출 신청 | 주문 내역 |
| :---: | :---: | :---: |
| <img src="docs/screenshots/delivery_cart.png" width="165"> | <img src="docs/screenshots/delivery_checkout.png" width="165"> | <img src="docs/screenshots/delivery_orders.png" width="165"> |
| 도서관 책을 최대 5권 담기 | 배송 주소와 배송비 확인 | 주문 단계와 반납일 확인 |

### 포인트 · 랭킹

| 내 정보 | 배지 | 도서관 순위 |
| :---: | :---: | :---: |
| <img src="docs/screenshots/profile.png" width="165"> | <img src="docs/screenshots/profile_badges.png" width="165"> | <img src="docs/screenshots/rank.png" width="165"> |
| 티어, 연속 활동, 활동 달력 | 배지 15종과 진행도 | 월간 순위와 명예의 전당 |

> 주문 내역과 기록 상세 화면의 책·문구는 예시로 넣은 데이터입니다.

## 주요 기능

- **지도**: 카카오맵에 창원시 도서관 15곳 표시, 창원시 경계선 안으로 지도 범위 고정
- **책 정보 조회**: 바코드 스캔 또는 ISBN 입력 (카카오 책 검색 API)
- **도서관 방문 인증**: 도서관에서 사진을 찍으면 글자 인식(Tesseract OCR)으로 도서관 확인
- **독서 기록**: 작성·수정·삭제, 공감
- **도서 배달**: 창원시 도서관 소장 도서 검색, 장바구니, 대출 신청, 주문 상태와 반납 신청
- **포인트 · 게임 요소**: 개인 티어(브론즈~다이아), 연속 활동 보너스, 배지 15종, 도서관별 월간 시즌 랭킹과 도서관 레벨, 명예의 전당

### 포인트 규칙

| 활동 | 포인트 |
| --- | --- |
| 도서관 방문 인증 (도서관별 하루 1회) | +50P |
| 처음 가 본 도서관 | +100P |
| 독서 기록 (하루 3개까지) | +30P |
| 내 기록이 받은 공감 | +5P |
| 연속 활동 3일 / 7일마다 | +30P / +100P |
| 배지 획득 | +50P |

점수 규칙은 `capston_design/game.py`에서 바꾸고, `flask --app app rebuild-points`로 기존 활동에 다시 적용합니다.

## 기술 스택

- **백엔드**: Python, Flask, SQLAlchemy, MySQL
- **프런트엔드**: Jinja 템플릿, 바닐라 JS, Pretendard 글꼴
- **외부 API**: 카카오맵 JavaScript API, 카카오 책 검색 API
- **기타**: OpenCV · pyzbar(바코드), Tesseract OCR(방문 인증), BeautifulSoup(도서관 소장 도서 검색)

## 폴더 구성

```
capston_design/      Flask 앱
  app.py             앱 설정·실행
  models.py          DB 테이블
  points.py          포인트·연속 활동·배지 지급, 시즌 순위 계산
  game.py            포인트·티어·배지 규칙 (점수 숫자)
  books.py           카카오 책 검색
  scan.py            바코드·도서관 간판 글자 인식
  libraries.py       도서관 목록·좌표
  routes/            화면·API 주소 (pages, auth, records, visit, rank, delivery)
  seed_test_data.py  테스트 사용자·활동 데이터 생성
  templates/         화면 (Jinja)
  static/            css, js, 로고, 창원시 경계 데이터
  쿼리.sql           DB 테이블 생성
docs/screenshots/    README 화면 이미지
presentations/       발표자료, 졸업논문, 시연영상
ChangwonLib_image/   도서관 사진 압축파일 (100MB 제한 때문에 두 조각으로 나눠 저장)
```

`ChangwonLib_image`의 조각은 PowerShell에서 다음 명령으로 합칩니다.

```
cmd /c copy /b lib_image.zip.001+lib_image.zip.002 lib_image.zip
```

## 실행 방법

1. 사전 설치: Python 3.12, MySQL 8, [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki) (`C:\Program Files\Tesseract-OCR`, 한국어 데이터 포함)
2. 패키지 설치

   ```
   cd capston_design
   pip install -r requirements.txt
   ```

3. MySQL에 `delivery_library` 데이터베이스를 만들고 `쿼리.sql` 실행
4. `.env.example`을 `.env`로 복사한 뒤 DB 접속 주소(`DATABASE_URL`)와 카카오 REST API 키 입력
5. 실행

   ```
   python app.py
   ```

   http://localhost:5500 접속 (같은 와이파이의 휴대폰에서는 `http://<PC IP>:5500`)

6. (선택) 테스트 데이터 생성: `python seed_test_data.py` — 테스트 사용자의 비밀번호는 아이디와 같습니다.
