"""DB 테이블 정의 (SQLAlchemy)"""
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash

db = SQLAlchemy()


# ---------- 회원·도서관·독서 기록 ----------

class User(db.Model):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 내부 번호
    username = db.Column(db.String(50), nullable=False)                    # 이름
    id = db.Column(db.String(50), unique=True, nullable=False)             # 로그인 아이디
    password = db.Column(db.String(255), nullable=False)                   # 해시값 (원문은 저장하지 않음)
    age = db.Column(db.Integer, nullable=False)
    email = db.Column(db.String(50), unique=True, nullable=False)


class Library(db.Model):
    __tablename__ = 'libraries'
    library_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    library_name = db.Column(db.String(100), nullable=False, unique=True)


class UserRecord(db.Model):
    """독서 기록. 도서관에서 읽은 책과 인상 깊은 문구를 남긴다."""
    __tablename__ = 'user_record'
    record_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete="CASCADE"), nullable=False)
    library_id = db.Column(db.Integer, db.ForeignKey('libraries.library_id', ondelete="CASCADE"), nullable=False)
    isbn = db.Column(db.String(13), nullable=False)
    highlight = db.Column(db.Text, nullable=True)  # 인상 깊은 문구
    memo = db.Column(db.Text, nullable=True)
    likes = db.Column(db.Integer, default=0)       # 공감 수
    visit_date = db.Column(db.DateTime, default=db.func.now())  # 작성 시각

    def to_dict(self):
        return {
            "record_id": self.record_id,
            "user_id": self.user_id,
            "library_id": self.library_id,
            "isbn": self.isbn,
            "highlight": self.highlight,
            "memo": self.memo,
            "likes": self.likes,
            "visit_date": self.visit_date.isoformat() if self.visit_date else None
        }


class LikesRecord(db.Model):
    """누가 어떤 기록에 공감했는지 (한 기록에 한 번만)"""
    __tablename__ = 'likes_record'
    like_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete="CASCADE"), nullable=False)  # 공감한 사람
    record_id = db.Column(db.Integer, db.ForeignKey('user_record.record_id', ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    __table_args__ = (db.UniqueConstraint('user_id', 'record_id', name='unique_user_record_like'),)

    def to_dict(self):
        return {
            "like_id": self.like_id,
            "user_id": self.user_id,
            "record_id": self.record_id
        }


# ---------- 포인트·배지 ----------

class LibraryVisit(db.Model):
    __tablename__ = 'library_visits'
    visit_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    library_id = db.Column(db.Integer, db.ForeignKey('libraries.library_id', ondelete='CASCADE'), nullable=False)
    method = db.Column(db.String(20), default='ocr')  # ocr(사진 인증) / manual(직접 선택)
    visited_at = db.Column(db.DateTime, default=db.func.now())


class PointEvent(db.Model):
    """포인트가 쌓일 때마다 한 줄씩 기록. 티어·시즌·랭킹은 모두 이 테이블에서 계산한다."""
    __tablename__ = 'point_events'
    event_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    library_id = db.Column(db.Integer, db.ForeignKey('libraries.library_id', ondelete='CASCADE'), nullable=True)  # 도서관과 무관한 보너스는 NULL
    kind = db.Column(db.String(20), nullable=False)    # visit / explore / record / like / streak / badge
    points = db.Column(db.Integer, nullable=False)
    label = db.Column(db.String(100), nullable=False)  # 화면에 보여줄 설명
    ref_id = db.Column(db.Integer, nullable=True)      # 관련 기록·방문 ID
    created_at = db.Column(db.DateTime, default=db.func.now(), index=True)


class UserBadge(db.Model):
    __tablename__ = 'user_badges'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    badge_code = db.Column(db.String(40), nullable=False)
    earned_at = db.Column(db.DateTime, default=db.func.now())
    __table_args__ = (db.UniqueConstraint('user_id', 'badge_code', name='unique_user_badge'),)


# ---------- 월간 리캡 ----------

class MonthlyRecap(db.Model):
    """끝난 달의 리캡. 한 번 만들면 다시 만들지 않는다."""
    __tablename__ = 'monthly_recaps'
    recap_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    month = db.Column(db.String(7), nullable=False)  # 예: 2026-11
    data = db.Column(db.JSON, nullable=False)        # 숫자, AI가 쓴 글, 추천책 (recap.py의 build_recap)
    created_at = db.Column(db.DateTime, default=db.func.now())
    __table_args__ = (db.UniqueConstraint('user_id', 'month', name='unique_user_month_recap'),)


# ---------- 도서 배달 ----------

class Order(db.Model):
    __tablename__ = 'orders'
    order_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    address = db.Column(db.String(255), nullable=False)  # 배송 주소
    created_at = db.Column(db.DateTime, default=db.func.now())


class OrderDetails(db.Model):
    """주문에 담긴 책 한 권"""
    __tablename__ = 'order_details'
    order_details_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id', ondelete='CASCADE'), nullable=False)
    book_title = db.Column(db.String(255), nullable=False)
    author = db.Column(db.String(255))
    library = db.Column(db.String(255))   # 소장 도서관
    image_url = db.Column(db.String(255))
    loan_status = db.Column(db.String(50), default="배송중")  # 배송중 / 대출중 / 수거중 / 반납완료


def hash_plain_passwords():
    """예전에 원문으로 저장한 비밀번호를 해시로 바꾼다. 이미 바꾼 것은 건너뛴다."""
    for user in User.query.filter(~User.password.startswith('scrypt:')):
        user.password = generate_password_hash(user.password)
    db.session.commit()


def init_db():
    """테이블이 없으면 만든다. 앱 컨텍스트 안에서 호출."""
    db.create_all()
    # create_all은 기존 테이블에 열을 추가하지 않으므로, 예전에 만든 likes_record에는 직접 추가
    if 'created_at' not in [c['name'] for c in db.inspect(db.engine).get_columns('likes_record')]:
        with db.engine.begin() as conn:
            conn.execute(db.text("ALTER TABLE likes_record ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
    # 예전 users.password는 50자라 해시가 들어가지 않으므로 먼저 늘린다
    password = next(c for c in db.inspect(db.engine).get_columns('users') if c['name'] == 'password')
    if password['type'].length < 255:
        with db.engine.begin() as conn:
            conn.execute(db.text("ALTER TABLE users MODIFY password VARCHAR(255) NOT NULL"))
    hash_plain_passwords()
