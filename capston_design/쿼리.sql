-- 사용자 --
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,  -- 디비에서 관리되는 순차적인 ID
    username VARCHAR(50) NOT NULL,              -- 이름
    id VARCHAR(50) NOT NULL UNIQUE,   -- 아이디 (중복 불가)
    password VARCHAR(50) NOT NULL,         -- 비밀번호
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


-- 사용자 point --
-- total_points는 계산된 열로 자동 업데이트됨 (방문 100점, 독서 기록 10점, 좋아요 3점)
CREATE TABLE user_library_points (
    point_id INT AUTO_INCREMENT PRIMARY KEY,  -- 고유 포인트 ID
    user_id INT NOT NULL,                     -- 사용자 ID (users 테이블 참조)
    library_id INT NOT NULL,                  -- 도서관 ID (libraries 테이블 참조)
    visit_count INT DEFAULT 0,                -- 방문 횟수
    record_count INT DEFAULT 0,               -- 독서 기록 횟수
    like_count INT DEFAULT 0,                 -- 좋아요 수
    total_points INT AS (visit_count * 100 + record_count * 10 + like_count * 3) STORED, -- 총 포인트
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (library_id) REFERENCES libraries(library_id) ON DELETE CASCADE
);


-- 도서관별 총 포인트 --
-- 레벨은 app.py에서 계산
-- 1레벨: 0 ~ 999 포인트
-- 2레벨: 1000 ~ 2999 포인트
-- 3레벨: 3000 ~ 5999 포인트
-- 4레벨: 6000 ~ 9999 포인트
-- 5레벨: 10000 포인트 이상
CREATE TABLE library_total_points (
    library_id INT PRIMARY KEY,       -- 도서관 ID (libraries 테이블 참조)
    total_points INT DEFAULT 0,       -- 해당 도서관의 총 포인트
    FOREIGN KEY (library_id) REFERENCES libraries(library_id) ON DELETE CASCADE
);


-- 공감(좋아요) 기록 --
CREATE TABLE likes_record (
    like_id INT AUTO_INCREMENT PRIMARY KEY,  -- 고유 ID
    user_id INT NOT NULL,                    -- 사용자 ID (users 테이블 참조)
    record_id INT NOT NULL,                  -- 공감한 기록 ID (user_record 테이블 참조)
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


-- 초기 데이터 --
INSERT INTO libraries (library_name) VALUES
    ('국립창원대도서관'), ('경남대표도서관'), ('상남도서관'), ('성산도서관'),
    ('진해도서관'), ('진해기적의도서관'), ('동부도서관'), ('마산회원도서관'),
    ('최윤덕도서관'), ('내서도서관'), ('고향의봄도서관'), ('중리초등복합시설도서관'),
    ('명곡도서관'), ('마산합포도서관'), ('창원중앙도서관');

INSERT INTO library_total_points (library_id, total_points)
SELECT library_id, 0
FROM libraries;
