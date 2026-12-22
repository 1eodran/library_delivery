-- 사용자 --
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,  -- 디비에서 관리되는 순차적인 ID
    username VARCHAR(50) NOT NULL,              -- 이름
    id VARCHAR(50) NOT NULL UNIQUE,   -- 아이디 (중복 불가)
    password VARCHAR(255) NOT NULL,        -- 비밀번호 (해시값)
    age INT NOT NULL,                       -- 나이
    email VARCHAR(50) NOT NULL UNIQUE      -- 이메일 (중복 불가)
);


-- 도서관 --
CREATE TABLE libraries (
    library_id INT AUTO_INCREMENT PRIMARY KEY,  -- 도서관 고유 ID
    library_name VARCHAR(100) NOT NULL UNIQUE   -- 도서관 이름
);


-- 사용자 독서기록(도서관별) --
CREATE TABLE user_record (
    record_id INT AUTO_INCREMENT PRIMARY KEY,    -- 고유 기록 ID
    user_id INT NOT NULL,                        -- 사용자 ID (users 테이블 참조)
    library_id INT NOT NULL,                     -- 도서관 ID (libraries 테이블 참조)
    isbn VARCHAR(13) NOT NULL,                   -- 읽은 책 ISBN
    highlight TEXT,                              -- 인상깊은 글귀
    memo TEXT,                                   -- 메모
    likes INT DEFAULT 0,                         -- 좋아요 수
    visit_date DATETIME DEFAULT CURRENT_TIMESTAMP, -- 방문 날짜/시간
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (library_id) REFERENCES libraries(library_id) ON DELETE CASCADE
);


-- 공감(좋아요) 기록 --
CREATE TABLE likes_record (
    like_id INT AUTO_INCREMENT PRIMARY KEY,  -- 고유 ID
    user_id INT NOT NULL,                    -- 사용자 ID (users 테이블 참조)
    record_id INT NOT NULL,                  -- 공감한 기록 ID (user_record 테이블 참조)
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP, -- 공감한 시간
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (record_id) REFERENCES user_record(record_id) ON DELETE CASCADE,
    UNIQUE (user_id, record_id)              -- 중복 방지: 같은 사용자가 같은 기록에 공감 못함
);


-- 주문 --
CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY, -- 주문 고유 ID
    user_id INT NOT NULL,                    -- 사용자 ID (users 테이블 참조)
    address VARCHAR(255) NOT NULL,           -- 배송 주소
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP, -- 주문 생성 시간
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);


-- 주문 상세 --
CREATE TABLE order_details (
    order_details_id INT AUTO_INCREMENT PRIMARY KEY,  -- 주문 상세 ID
    order_id INT NOT NULL,                            -- 주문 ID (외래키)
    book_title VARCHAR(255) NOT NULL,                -- 책 제목
    author VARCHAR(255),                              -- 저자
    library VARCHAR(255),                             -- 소장 도서관
    image_url VARCHAR(255),                           -- 이미지 URL
    loan_status VARCHAR(50) DEFAULT '배송중',        -- 대출 상태 (대출중, 배달중, 수거중, 반납완료)
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);


-- 도서관 방문 인증 --
CREATE TABLE library_visits (
    visit_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,                          -- 사용자 ID (users 테이블 참조)
    library_id INT NOT NULL,                       -- 도서관 ID (libraries 테이블 참조)
    method VARCHAR(20) DEFAULT 'ocr',              -- ocr(사진 인증) / manual(직접 선택) / backfill(재계산 시 보충)
    visited_at DATETIME DEFAULT CURRENT_TIMESTAMP, -- 방문 시간
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (library_id) REFERENCES libraries(library_id) ON DELETE CASCADE
);


-- 포인트 내역 --
-- 포인트 규칙은 game.py, 티어·도서관 레벨·시즌 순위는 모두 이 테이블에서 계산
CREATE TABLE point_events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,                          -- 포인트를 받은 사용자
    library_id INT NULL,                           -- 도서관 시즌 포인트에 들어가는 도서관 (연속 활동·배지 보너스는 NULL)
    kind VARCHAR(20) NOT NULL,                     -- visit / explore / record / like / streak / badge
    points INT NOT NULL,
    label VARCHAR(100) NOT NULL,                   -- 화면에 보여줄 설명
    ref_id INT NULL,                               -- 관련 방문·기록·공감 ID
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX (created_at),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (library_id) REFERENCES libraries(library_id) ON DELETE CASCADE
);


-- 획득한 배지 --
CREATE TABLE user_badges (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    badge_code VARCHAR(40) NOT NULL,               -- game.py의 BADGES 코드
    earned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, badge_code),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);


-- 월간 리캡 --
CREATE TABLE monthly_recaps (
    recap_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    month VARCHAR(7) NOT NULL,                     -- 예: 2026-11
    data JSON NOT NULL,                            -- 숫자, AI가 쓴 글, 추천책
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, month),                       -- 한 달에 하나
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);


-- 초기 데이터 --
INSERT INTO libraries (library_name) VALUES
    ('국립창원대도서관'), ('경남대표도서관'), ('상남도서관'), ('성산도서관'),
    ('진해도서관'), ('진해기적의도서관'), ('동부도서관'), ('마산회원도서관'),
    ('최윤덕도서관'), ('내서도서관'), ('고향의봄도서관'), ('중리초등복합시설도서관'),
    ('명곡도서관'), ('마산합포도서관'), ('창원중앙도서관');