# 배달도서관 · 도서관 책을 배달로 빌려요

**읽은 만큼 우리 동네 도서관이 자라요**

국립창원대학교 컴퓨터공학과 졸업작품 · 1인 개발 (기획 · 프론트엔드 · 백엔드 · DB · 발표)

창원시 공공도서관 13곳의 책을 검색해 집에서 배달받는 웹 서비스입니다. 도서관에 가거나 독서 기록을 남기면 지도 위의 도서관이 자라고, 한 달이 끝나면 AI가 독서 기록을 돌아보며 다음에 읽을 책을 추천합니다. 지금은 창원시만 지원하지만 전국으로 [확장 가능한 구조](#한계와-확장-가능성)입니다.

<img src="docs/screenshots/demo_v3_full.gif" width="720" alt="책 앞표지의 도서관 이름과 뒷면 바코드를 인식해 독서 기록을 남기고, 도서관 순위 확인, 책 배달 신청, AI 월간 리캡까지 보여 주는 시연 화면">

[전체 시연 영상 (1분 22초)](https://github.com/1eodran/library_delivery/releases/download/v3.0/v3_demo.mp4) · 카메라 자리에는 직접 찍은 책 사진을 넣었습니다.

| 버전 | 기간 | 내용 |
| :---: | :---: | --- |
| **v1** | 2024.09 – 2025.05 | 졸업작품 제출 · 발표 |
| **v2** | 2026.10 | 배달 앱 같은 화면, 포인트 · 랭킹, 백엔드 분리, Docker 배포 준비 |
| **v3** | 2026.12 | AI 월간 리캡과 책 추천, 누적 도서관 레벨(10단계)과 전체 순위, 목록 페이지 나누기 |

[기획 배경](#기획-배경) · [주요 화면](#주요-화면) · [아키텍처](#아키텍처) · [v1 → v2](#v1--v2-고도화) · [v3 누적 레벨 · 순위](#v3-누적-레벨--순위) · [v3 월간 리캡](#v3-월간-리캡) · [트러블슈팅](#트러블슈팅) · [실행 방법](#실행-방법)

| 창원시 도서관 13곳 | 배달 신청 | 졸업작품 평가 |
| :---: | :---: | :---: |
| 1,932,431권(v1 당시)의 대출 정보를 실시간 검색 | 도서관 선택 → 검색 → 담기 → 신청, **4단계** | 발표 조 외부평가 점수 **1위** |

## 기획 배경

도서관은 늘었지만 이용하는 사람은 줄고 있습니다. 2009~2019년 전국 공공도서관 수는 61.3% 늘었지만 대출자 수는 오히려 줄었고, 2024년 조사에서 성인 약 60%는 1년 동안 책을 한 권도 읽지 않았습니다. 독서가 줄어드는 이유로는 시간 부족, 책값 같은 비용 부담, 영상 등 다른 매체의 증가를 들 수 있습니다.

창원시에도 책 배달 서비스가 있었지만 쓰기 어려웠습니다.

| 구분 | 기존 책 배달 서비스 | 배달도서관 |
| --- | --- | --- |
| 이용 대상 | 장애인 · 임산부 · 영유아 양육자 | 누구나 |
| 책 찾기 | 엑셀 목록을 보고 확인 | 13곳 소장 도서를 검색해 대출 가능 여부를 바로 확인 |
| 신청 | 게시판에 글을 써서 대출 · 반납 신청 | 담기 → 주소 입력 → 신청, 진행 단계와 반납일 표시, 반납은 버튼 하나 |

그래서 목표를 **더 재미있는 콘텐츠와 도서 배달로 독서를 늘리는 것**으로 잡았습니다. 누구나 도서관 13곳의 책을 검색해 배달받고, 도서관 키우기와 월간 리캡으로 재미있게 독서를 이어 가는 서비스입니다.

요구사항은 직접 들어 보고 정했습니다. 경남대표도서관에서 **사서 2명, 20 · 30대 이용자 2명, 50 · 60대 이용자 2명**을 만나 미리 만든 PPT로 서비스 흐름을 보여 주며 질문했습니다.

기존 독서 앱과 겹치지 않는 아이디어를 찾는 데 가장 오래 걸렸습니다. 기록에서 끝나는 앱이 아니라 **도서관 책을 실제로 빌리게 만드는 것**을 차별점으로 정해, 책 배달과 도서관 방문 인증을 묶었습니다.

## 주요 화면

도서관에 방문하거나 독서 기록을 남기면 포인트가 쌓여, 내 등급이 브론즈에서 다이아까지 오르고 지도 위의 도서관도 Lv1에서 Lv10까지 자랍니다.

<img src="docs/screenshots/library_levels.svg" width="720" alt="개인 등급 브론즈, 실버, 골드, 플래티넘, 다이아 5단계와, Lv1 작은 건물에서 층, 깃발, 왕관, 별관, 돔, 별이 더해져 Lv10 무지개빛 건물이 되는 도서관 10단계">

<table>
<tr><th width="33%">홈 · 도서관 지도</th><th width="33%">책 찾기 · 담기</th><th width="33%">주문 내역</th></tr>
<tr><td align="center" valign="top"><img src="docs/screenshots/home.png" width="220" alt="누적 포인트에 따라 Lv4~Lv9 건물로 자란 창원시 도서관 지도"><br>포인트에 따라 자라는<br>도서관 15곳</td><td align="center" valign="top"><img src="docs/screenshots/delivery_cart.png" width="220" alt="도서관을 고르고 검색한 책을 담는 화면"><br>대출 가능 여부 확인<br>한 번에 5권까지 담기</td><td align="center" valign="top"><img src="docs/screenshots/delivery_orders.png" width="220" alt="주문 단계와 반납일을 보여 주는 주문 내역"><br>배송 단계와 반납일<br>버튼 하나로 반납 신청</td></tr>
</table>

<table>
<tr><th width="33%">독서 기록</th><th width="33%">내 정보</th><th width="33%">도서관 순위</th></tr>
<tr><td align="center" valign="top"><img src="docs/screenshots/record.png" width="220" alt="인상 깊은 문구와 메모를 담은 기록 상세"><br>바코드로 책 찾기<br>문구 · 메모 · 공감</td><td align="center" valign="top"><img src="docs/screenshots/profile.png" width="220" alt="티어와 연속 활동, 활동 달력"><br>티어와 활동 달력<br>배지 15종</td><td align="center" valign="top"><img src="docs/screenshots/rank.png" width="220" alt="도서관 레벨과 누적 포인트, 이번 달 · 전체 순위 탭"><br>이번 달 · 전체 순위<br>지난 시즌 1위 기록</td></tr>
</table>

<table>
<tr><th width="33%">리캡 · 한 달 요약</th><th width="33%">리캡 · 이달의 나</th><th width="33%">리캡 · 추천 책</th></tr>
<tr><td align="center" valign="top"><img src="docs/screenshots/recap_stats.png" width="220" alt="한 달 동안 모은 문장 수, 도서관 방문, 받은 공감"><br>모은 문장 · 방문 · 공감<br>한 달을 숫자로</td><td align="center" valign="top"><img src="docs/screenshots/recap_theme.png" width="220" alt="한 달의 문구를 읽고 AI가 쓴 한마디"><br>AI가 문구를 읽고<br>쓴 한마디</td><td align="center" valign="top"><img src="docs/screenshots/recap_book.png" width="220" alt="AI가 추천한 책과 이유"><br>내 문구와 이어지는<br>책 한 권과 추천 이유</td></tr>
</table>

**사진에 없는 기능**

- **도서관 혼잡도.** 최근 10분 안에 위치가 확인된 이용자 중 도서관 반경 100m 안에 있는 사람 수를 세어 쾌적 · 보통 · 높음으로 보여 줍니다.
- **순위 공유.** 내 순위, 티어, 연속 활동을 이미지 한 장으로 저장합니다.
- **도서관 수.** 책 검색은 창원시 통합검색에 있는 13곳, 지도와 방문 인증은 국립창원대도서관과 경남대표도서관을 더한 15곳입니다.

> 주문 내역, 기록 상세, 책 정보 화면의 책 · 문구는 예시로 넣은 데이터입니다. 나머지 화면(10개씩 나눠 보는 기록 목록, 대출 신청, 배지)은 [docs/screenshots](docs/screenshots)에 있습니다.

## 기술 스택

| 구분 | 사용 기술 | 프로젝트에서 맡은 일 |
| --- | --- | --- |
| 백엔드 | Python 3.12, Flask, Flask-SQLAlchemy | 화면 · API, 주문 · 방문 · 기록 처리, 포인트 계산 |
| 데이터베이스 | MySQL 8 | 회원, 주문, 독서 기록, 방문, 포인트, 배지 저장 |
| 수집 | requests, BeautifulSoup (v1은 Selenium) | 창원시 도서관사업소 통합검색 결과를 검색할 때마다 크롤링 |
| 인식 | OpenCV, Tesseract OCR, pyzbar | 사진 속 도서관명 인식, 책 뒷면 바코드에서 ISBN 읽기 |
| 외부 API | 카카오맵 JavaScript API, 카카오 책 검색 API | 도서관 지도, ISBN으로 책 정보 조회, AI가 추천한 책 확인 |
| AI | Groq API (`openai/gpt-oss-120b`) | 월간 리캡 글과 책 추천 (v3) |
| 프론트엔드 | Jinja 템플릿, 바닐라 JS, Pretendard | 모바일 화면, 카메라 촬영, 장바구니 |
| 배포 | Docker, gunicorn | Tesseract까지 묶은 서버 이미지 (v2, 배포 준비) |
| CI | GitHub Actions | PR마다 pytest와 Docker 빌드 검사, main에 병합되면 이미지를 GHCR에 올림 |

## 아키텍처

```mermaid
flowchart LR
    U["브라우저 (노트북 · 폰)<br/>Jinja 화면 · JS"]
    F["Flask<br/>localhost:5500"]
    DB[("MySQL")]
    LIB["창원시 도서관사업소<br/>통합검색 사이트"]
    K["카카오 책 검색 API"]
    M["카카오맵 JS API"]
    G["Groq LLM API"]
    O["OpenCV · Tesseract<br/>pyzbar"]

    U -->|"검색 · 주문 · 기록 · 방문"| F
    F -->|"회원 · 주문 · 기록 · 포인트"| DB
    F -->|"검색할 때마다 크롤링"| LIB
    F -->|"ISBN · 추천책 확인"| K
    F -->|"이달의 문구 · 메모"| G
    F -->|"사진"| O
    U -->|"도서관 지도"| M

    classDef client fill:#e7f4f0,stroke:#347665,color:#143e36
    classDef app fill:#eaf1fb,stroke:#53739d,color:#1f3653
    classDef external fill:#fff4df,stroke:#ac823a,color:#513a15
    class U client
    class F,O app
    class DB,LIB,K,M,G external
```

도서관 소장 정보는 DB에 미리 담아 두지 않고 검색할 때마다 도서관사업소 사이트에서 가져옵니다. 대출 가능 여부가 계속 바뀌기 때문입니다. 지도는 브라우저가 카카오맵을 직접 불러 그립니다.

| 기술 | 고른 이유 |
| --- | --- |
| 실시간 크롤링 | 대출 · 소장 정보가 도서관사업소 사이트에만 있고 API나 공개 DB가 없음. 미리 모아 두면 대출 가능 여부가 금방 틀려짐 |
| Flask | 관리자 기능이 필요 없고 구조를 직접 고칠 일이 많아, Django 대신 가벼운 Flask를 선택 |
| MySQL | 회원 · 주문 · 주문 도서 · 기록 · 포인트처럼 서로 연결된 데이터를 외래 키로 묶기 위해 |
| Docker | Tesseract 같은 시스템 프로그램까지 이미지 하나로 묶어 어느 서버에서든 같은 환경으로 실행 |

### 화면 흐름

```mermaid
flowchart TB
    HOME["홈 · 도서관 지도"]
    SEARCH["도서관 선택 · 책 검색"]
    CART["장바구니 (최대 5권)"]
    ORDER["주소 입력 · 대출 신청"]
    ORDERS["주문 내역"]
    VISIT["도서관 인증<br/>사진 촬영 또는 목록에서 선택"]
    SCAN["바코드 · ISBN으로 책 찾기"]
    WRITE["문구 · 메모 기록"]
    BOARD["기록 목록 · 공감"]
    RANK["도서관 순위 · 내 정보"]
    RECAP["월간 리캡<br/>한 달 요약 · 이달의 나 · 추천 책"]

    HOME -->|"책 배달"| SEARCH
    SEARCH -->|"담기"| CART
    CART -->|"신청"| ORDER
    ORDER --> ORDERS
    ORDERS -->|"반납 신청"| ORDERS
    HOME -->|"기록하기"| VISIT
    HOME -->|"지도 · 내 정보"| RANK
    VISIT -->|"인증 후"| SCAN
    SCAN --> WRITE
    WRITE --> BOARD
    VISIT -->|"포인트"| RANK
    WRITE -->|"포인트"| RANK
    WRITE -->|"한 달 기록 (AI가 읽음)"| RECAP
    RANK -->|"내 정보에서, 한 달이 끝나면"| RECAP

    classDef main fill:#e7f4f0,stroke:#347665,color:#143e36
    class HOME,ORDERS,RANK,RECAP main
```

### 데이터 모델

```mermaid
erDiagram
    users ||--o{ orders : "배달 신청"
    orders ||--|{ order_details : "책 1~5권"
    users ||--o{ user_record : "독서 기록"
    libraries ||--o{ user_record : "어느 도서관 책"
    users ||--o{ likes_record : "공감"
    user_record ||--o{ likes_record : "받은 공감"
    users ||--o{ library_visits : "방문 인증"
    libraries ||--o{ library_visits : "방문한 도서관"
    users ||--o{ point_events : "포인트"
    users ||--o{ user_badges : "배지"
    users ||--o{ monthly_recaps : "월간 리캡"
```

| 테이블 | 저장하는 내용 |
| --- | --- |
| `orders` · `order_details` | 배송 주소, 신청한 책의 제목 · 저자 · 소장 도서관, 대출 상태(배송중 · 대출중 · 수거중 · 반납완료) |
| `user_record` · `likes_record` | ISBN, 인상 깊은 문구, 메모, 공감 수와 누가 공감했는지 |
| `library_visits` | 방문한 도서관과 인증 방법(사진 인식 · 직접 선택) |
| `point_events` · `user_badges` | 포인트를 받은 이유와 점수, 받은 배지. 순위와 티어는 이 기록을 합산해 계산 |
| `monthly_recaps` | 끝난 달의 리캡. 한 번 만들면 저장해 두고 다시 씀 |

포인트를 합계 숫자 하나로 두지 않고 받은 이유마다 한 줄씩 남깁니다. 그래서 점수 규칙을 바꾸면 `flask --app app rebuild-points`로 지난 활동 전체에 다시 적용할 수 있습니다.

주문과 주문 도서는 한 트랜잭션으로 저장합니다. 책 저장 중 오류가 나면 주문도 함께 취소됩니다.

비밀번호는 원문 대신 해시값(scrypt)으로 저장합니다.

### 소스 위치

```text
library_delivery/
├── capston_design/                # Flask 앱
│   ├── app.py                     # 앱 설정 · 실행
│   ├── models.py                  # DB 테이블
│   ├── routes/                    # 화면 · API (pages, auth, records, visit, rank, recap, delivery)
│   ├── books.py                   # 카카오 책 검색
│   ├── recap.py                   # 월간 리캡 (숫자 계산, AI 호출, 추천책 확인)
│   ├── scan.py                    # 바코드 · 도서관명 인식
│   ├── libraries.py               # 도서관 목록 · 좌표
│   ├── points.py                  # 포인트 · 배지 지급, 시즌 순위 계산
│   ├── game.py                    # 포인트 · 티어 · 배지 규칙
│   ├── seed_test_data.py          # 테스트 데이터 생성
│   ├── tests/                     # 자동 테스트 (pytest)
│   ├── templates/, static/        # 화면 (Jinja), css · js · 지도 경계 데이터
│   ├── 쿼리.sql                   # DB 테이블 생성
│   ├── Dockerfile                 # 배포용 이미지
│   └── docker-compose.yml         # 웹 서버 + MySQL 실행
├── deploy/                        # AWS 배포 안내, HTTPS(Caddy), DB 백업
├── db_backup/                     # DB 백업 (테스트용 가상 데이터)
├── docs/screenshots/              # README 화면 이미지
└── presentations/                 # v1 발표자료, 졸업논문
```

v1 시연영상과 인식 테스트에 쓴 도서관 사진은 [v1.0 릴리스](https://github.com/1eodran/library_delivery/releases/tag/v1.0)에서 받을 수 있습니다.

## 주요 API

| 기능 | 메서드 | 경로 |
| --- | --- | --- |
| 도서관 소장 도서 검색 | POST | `/searchlibchangwon` |
| 배달 신청 · 주문 내역 · 반납 신청 | POST, GET, POST | `/submit_order`, `/get_orders`, `/return_request` |
| 도서관명 인식 · 방문 인증 | POST | `/scan-library`, `/api/visit` |
| 도서관 혼잡도 | POST | `/check-congestion` |
| 바코드 인식 · ISBN 조회 | POST | `/scan-barcode`, `/submit-isbn` |
| 독서 기록 작성 · 수정 · 삭제 · 공감 | POST, POST, DELETE, POST | `/user_records`, `/update_record/<id>`, `/delete_record/<id>`, `/update_likes` |
| 도서관 순위 · 지도 데이터 · 내 정보 | GET | `/rank`, `/api/map`, `/api/me` |
| 월간 리캡 화면 · 내용 | GET, POST | `/recap?month=YYYY-MM`, `/api/recap` |
| 회원가입 · 로그인 · 아이디 중복 확인 | POST | `/join_done`, `/login_action`, `/check_id_duplicate` |

## v1 → v2 고도화

| 구분 | v1 (2025.05 졸업작품) | v2 (2026.10 고도화) |
| --- | --- | --- |
| 책 정보 API | 네이버 책 검색 API | 네이버 API 서비스 종료로 **카카오 책 검색 API**로 교체 |
| 도서관 크롤링 | Selenium | requests + BeautifulSoup |
| 화면 | 기본 웹 화면 | 담기 → 신청 → 주문 내역으로 이어지는 배달 앱 같은 화면 |
| 참여 요소 | 독서 기록 · 도서관 혼잡도 | 여기에 포인트, 티어, 배지 15종, 도서관별 월간 랭킹을 더함 |
| 백엔드 구조 | `app.py` 한 파일 | 화면 · 인증 · 기록 · 방문 · 랭킹 · 배달별 파일로 분리 (`routes/`) |
| 배포 | 발표 · 시연 때 ngrok으로 임시 공개 | Docker 이미지로 묶어 서버 배포 준비 |

## v3 누적 레벨 · 순위

처음에는 도서관 레벨과 순위가 달마다 0점으로 돌아갔습니다. 한 달만 하고 초기화되면 아쉬워서 더 열심히 할 이유가 줄어든다고 보고, **레벨은 누적 포인트로** 바꿨습니다.

| 구분 | 기준 | 이유 |
| --- | --- | --- |
| 도서관 레벨 | 누적 포인트, Lv1~Lv10 (Lv10은 40,000P) | 새 달이 되어도 키워 온 도서관이 줄어들지 않음 |
| 도서관 순위 | **이번 달**과 **전체(누적)** 를 탭으로 전환 | 이번 달 경쟁과 오래 쌓은 기록을 모두 보여 줌 |
| 지도 · 명예의 전당 | 지도 1위 표시는 누적 1위, 명예의 전당은 시즌별 1위 | 지난 시즌 기록은 그대로 남김 |
| 목록 | 내 독서 기록 · 서평을 10개씩 페이지로 나눔, 서평은 검색도 유지 | 기록이 많아도 한 화면이 길어지지 않음 |

- **포인트 규칙.** 도서관 방문 50P(도서관별 하루 한 번), 처음 가 본 도서관 100P, 독서 기록 30P(하루 3개까지), 내 기록이 받은 공감 5P가 쌓입니다. 연속 활동과 배지 보너스는 개인 티어에만 더하고 도서관 레벨에는 넣지 않습니다.
- **레벨 기준.** 테스트 데이터로 15곳이 Lv2~Lv9에 고르게 나뉘도록 기준을 정했습니다. 높은 레벨이 흔해지면 `game.py`의 `LIBRARY_LEVELS`에 값을 더하고 `game.js`의 `MAX_BUILDING_LEVEL` · `LEVEL_COLORS`를 함께 늘리면 단계를 더 만들 수 있습니다.
- **건물 모양.** Lv1~Lv10은 층과 깃발, 왕관, 별관, 돔, 별, 무지갯빛으로 모양이 달라집니다. 이미지 파일 없이 SVG로 그립니다.

## v3 월간 리캡

끝난 달의 기록을 카드로 넘겨 보며 돌아보고, 마지막에 다음 달에 읽을 책 한 권을 추천받습니다. 내 정보 화면에서 엽니다.

AI는 틀릴 수 있다고 보고 역할을 나눴습니다.

| 내용 | 만드는 곳 | 이유 |
| --- | --- | --- |
| 기록 · 방문 · 공감 수, 도서관 순위 | DB | 숫자는 AI에게 맡기지 않음 |
| 이달의 한마디 | AI | 여러 문구의 공통된 생각을 읽는 일 |
| 이달의 한 문장 | AI가 기록 번호만 고르고 원문은 DB에서 | AI가 문구를 바꿔 쓰는 것을 막음 |
| 다음 달 추천 책 | AI가 후보 5권을 내고 카카오 책 검색으로 확인 | 실제로 있고 아직 읽지 않은 책만 보여 줌 |

- **모델 선택.** 테스트 데이터로 만든 리캡 5개를 두 모델에 똑같이 보냈습니다. `gpt-oss-20b`는 5개 모두 답변 형식이 깨졌고, `gpt-oss-120b`는 5개 모두 성공해 응답에 2.9~4.5초가 걸렸습니다.
- **책 확인.** 처음에는 후보 25권 중 11권만 통과했습니다. 없는 책도 있었지만 '도스토옙스키 · 도스토예프스키'처럼 저자 표기가 달라 떨어진 책도 있어, 성이 비슷하면 같은 저자로 보도록 고치고 프롬프트도 다듬었습니다. 다시 만든 후보 25권은 21권이 통과했습니다.
- **무료 한도.** 분당 8,000토큰을 넘지 않도록 기록은 최대 30개까지 고르게 골라 보내고, 한도에 걸리면 30초 안에서 한 번 기다렸다 다시 시도합니다.
- **기록이 적은 달.** 독서 기록이 3개보다 적으면 AI를 부르지 않고 숫자 카드만 보여 줍니다.
- **실패 대비.** AI가 응답하지 않으면 숫자 카드만 보여 주고, 다음에 열 때 다시 만듭니다.
- **개인정보.** 책 정보와 문구, 메모만 보내고 이름과 아이디는 보내지 않습니다.

## 트러블슈팅

### 1. 도서관 데이터 API 부재 → 실시간 크롤링

**상황.** 창원시 도서관사업소 사이트에 모든 대출 · 소장 정보가 있지만 API나 공개 DB가 없었습니다.

**선택.** 정해 둔 시점에 한 번 모아 두면 대출 가능 여부가 금방 틀려집니다. 그래서 **사용자가 검색할 때마다 사이트를 실시간으로 크롤링**하는 방식을 골랐습니다. v1 당시 13곳의 소장 도서는 1,932,431권이었습니다.

**처리.** 결과 페이지에서 책 하나의 칸이 깨져 있으면 그 책만 건너뛰고, 사이트 응답 자체가 실패하면(20초 제한) 빈 목록 대신 오류 안내를 보여 줍니다.

### 2. 도서관명 OCR 인식 오류 → 이미지 전처리 · 유사도 비교

**증상.** 책에 붙은 도서관명 사진을 그대로 Tesseract에 넣으면 인식이 잘 되지 않았습니다.

**조치.** 영상처리 수업에서 배운 전처리를 적용했습니다. (`capston_design/scan.py`)

1. 양방향 필터로 잡음을 줄이고 글자 경계는 남김
2. 흑백으로 바꾼 뒤 Otsu 이진화로 글자와 배경을 분리
3. 인식한 글자를 정규표현식으로 정리하고, `difflib` 유사도로 도서관 이름 목록에서 가장 가까운 이름을 선택

**확인.** 도서관 10곳에서 직접 빌린 책으로 테스트해 5초 이내에 인식했습니다. 그래도 실패하면 도서관을 직접 고를 수 있게 했습니다.

### 3. 1인 개발의 오류 검증 부담 → 백엔드 기능별 분리

**어려움.** v1 당시 GPT-3.5는 화면을 원하는 모양으로 만들어 주지 못해, 생성된 화면을 직접 하나씩 조정했습니다. 백엔드는 GPT가 만든 코드의 오류를 찾고 맞게 동작하는지 검증하는 일이 가장 어려웠습니다.

**바꾼 점.** v2에서는 AI에게 맡기기 전에 계획을 먼저 세우고, 한 파일에 몰려 있던 백엔드를 기능별 파일로 나눠 오류가 난 곳을 바로 찾을 수 있게 했습니다.

### 4. AWS 서버 비용 부담 → ngrok 임시 공개

처음에는 AWS에 서버를 올렸지만 졸업작품 기간 내내 인스턴스를 켜 두는 비용이 부담돼, 발표와 시연은 ngrok으로 내 PC의 서버를 임시 공개했습니다. 발표회에서는 관람객이 자기 스마트폰으로 직접 접속해 사용했습니다. v2에서는 Docker 이미지를 만들어 상시 운영 서버로 옮길 준비를 했습니다.

## 한계와 확장 가능성

현재 지원하는 지역은 창원시 도서관 13곳뿐입니다. 책 정보, 기록, 포인트, 배달 신청은 지역과 상관없이 동작합니다. 새 도시를 추가할 때는 도서관 목록과 소장 도서 검색을 그 지역에 맞추면 됩니다.

| 구분 | 기능 | 이유 |
| --- | --- | --- |
| 그대로 사용 | 책 정보 조회 | 전국 공통인 ISBN과 카카오 책 검색 API 사용 |
| 그대로 사용 | 독서 기록, 포인트 · 배지, 도서관 순위, 배달 신청 | 도서관을 번호나 이름으로만 구분해 지역에 묶이지 않음 |
| 지역별로 추가 | 도서관 목록 | 이름과 좌표(`libraries.py`), 지도와 방문 인증에 사용 |
| 지역별로 추가 | 소장 도서 검색 | 지금은 창원시 도서관사업소 사이트를 크롤링(`routes/delivery.py`) |

**대출 상태 관리.** 신청(배송중)과 반납 신청(수거중)은 화면에서 처리되지만, 대출중과 반납완료로 바꾸는 사서용 화면은 아직 없습니다. 실제로 운영하려면 이 화면이 필요합니다.

**전국으로 넓히는 방법.** 도시마다 크롤러를 만들면 사이트가 바뀔 때마다 고쳐야 합니다. 그래서 국립중앙도서관 [도서관 정보나루](https://www.data4library.kr/apiUtilization)의 공공 API로 도서관 목록과 책 소장 여부를 받아 오는 방식을 먼저 검토할 계획입니다. 실제 배달은 지역 도서관과의 협력이 필요합니다.

## 실행 방법

### 내 PC에서 실행

1. 사전 설치: Python 3.12, MySQL 8, [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki) (`C:\Program Files\Tesseract-OCR`, 한국어 데이터 포함)
2. 패키지 설치

   ```bash
   cd capston_design
   pip install -r requirements.txt
   ```

3. MySQL에 `delivery_library` 데이터베이스를 만들고 `쿼리.sql`을 실행합니다.
4. `.env.example`을 `.env`로 복사한 뒤 DB 접속 주소(`DATABASE_URL`)와 카카오 REST API 키, [Groq](https://console.groq.com) API 키(월간 리캡용)를 넣습니다. (`.env`는 git에서 제외됨)
5. 실행

   ```bash
   python app.py
   ```

   `http://localhost:5500`에 접속합니다. 같은 와이파이의 휴대폰에서는 `http://<PC IP>:5500`으로 접속합니다.

6. (선택) 테스트 데이터 생성: `python seed_test_data.py`. 테스트 사용자의 비밀번호는 아이디와 같습니다.
7. (선택) 자동 테스트: `pip install pytest` 후 `python -m pytest tests`. DB와 API 없이 실행됩니다.

### Docker로 실행

웹 서버와 MySQL이 함께 켜지고, Tesseract와 바코드 라이브러리, 테스트용 가상 데이터까지 준비됩니다. `.env.example`을 `.env`로 복사해 API 키와 `MYSQL_PASSWORD`를 넣은 뒤 실행합니다.

```bash
cd capston_design
docker compose up -d --build
```

브라우저에서 `http://localhost:5500`으로 접속합니다. `docker compose down`으로 멈춰도 데이터는 남습니다. AWS에 올리는 방법은 [deploy/README.md](deploy/README.md)에 있습니다.

카카오맵이 보이려면 접속하는 주소를 카카오 개발자 콘솔의 JavaScript SDK 도메인에 등록해야 합니다.
