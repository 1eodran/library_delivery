from flask import Flask, jsonify, request, render_template, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import desc
from sqlalchemy.sql import func
from PIL import Image
import base64
import cv2
import numpy as np
from pyzbar.pyzbar import decode
import requests
from flask_cors import CORS
import pytesseract
import difflib
import json
import re
from datetime import date, datetime, timedelta
import os
import sqlite3
from geopy.distance import geodesic

#웹크롤링
from bs4 import BeautifulSoup

from dotenv import load_dotenv
load_dotenv()

import game  # 포인트·티어·배지·시즌 규칙

app = Flask(__name__)
CORS(app)

#### ORM(SQLAlchemy) 설정
# SQLAlchemy 데이터베이스 설정
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# SQLAlchemy 초기화
db = SQLAlchemy(app)

# 데이터 모델
class User(db.Model):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # AUTO_INCREMENT ID
    username = db.Column(db.String(50), nullable=False)  # 이름
    id = db.Column(db.String(50), unique=True, nullable=False)  # 아이디
    password = db.Column(db.String(50), nullable=False)  # 비밀번호
    age = db.Column(db.Integer, nullable=False)  # 나이
    email = db.Column(db.String(50), unique=True, nullable=False)  # 이메일

class Library(db.Model):
    __tablename__ = 'libraries'
    library_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 도서관 고유 ID
    library_name = db.Column(db.String(100), nullable=False, unique=True)  # 도서관 이름

class UserRecord(db.Model):
    __tablename__ = 'user_record'
    record_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 고유 기록 ID
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete="CASCADE"), nullable=False)  # 사용자 ID (참조)
    library_id = db.Column(db.Integer, db.ForeignKey('libraries.library_id', ondelete="CASCADE"), nullable=False)  # 도서관 ID (참조)
    isbn = db.Column(db.String(13), nullable=False)  # 읽은 책 ISBN
    highlight = db.Column(db.Text, nullable=True)  # 인상 깊은 글귀
    memo = db.Column(db.Text, nullable=True)  # 메모
    likes = db.Column(db.Integer, default=0)  # 좋아요 수
    visit_date = db.Column(db.DateTime, default=db.func.now())  # 방문 날짜/시간
    
    def to_dict(self):
    #객체의 모든 속성을 딕셔너리로 변환합니다.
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
    __tablename__ = 'likes_record'
    like_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 고유 ID
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete="CASCADE"), nullable=False)  # 사용자 ID
    record_id = db.Column(db.Integer, db.ForeignKey('user_record.record_id', ondelete="CASCADE"), nullable=False)  # 공감한 기록 ID
    created_at = db.Column(db.DateTime, default=db.func.now())  # 공감한 시간

    # 중복 방지를 위한 Unique Constraint 설정
    __table_args__ = (db.UniqueConstraint('user_id', 'record_id', name='unique_user_record_like'),)

    def to_dict(self):
        #객체를 딕셔너리로 변환합니다. 필요에 따라 커스터마이징 가능.
        
        return {
            "like_id": self.like_id,
            "user_id": self.user_id,
            "record_id": self.record_id
        }
    
#### 게임 요소 (포인트·배지) 관련 테이블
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
    kind = db.Column(db.String(20), nullable=False)  # visit / explore / record / like / streak / badge
    points = db.Column(db.Integer, nullable=False)
    label = db.Column(db.String(100), nullable=False)  # 화면에 보여줄 설명
    ref_id = db.Column(db.Integer, nullable=True)  # 관련 기록·방문 ID
    created_at = db.Column(db.DateTime, default=db.func.now(), index=True)

class UserBadge(db.Model):
    __tablename__ = 'user_badges'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    badge_code = db.Column(db.String(40), nullable=False)
    earned_at = db.Column(db.DateTime, default=db.func.now())
    __table_args__ = (db.UniqueConstraint('user_id', 'badge_code', name='unique_user_badge'),)

# 주문 및 결제 관련 테이블 모델 추가
class Order(db.Model):
    __tablename__ = 'orders'
    order_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 주문 ID
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)  # 사용자 ID
    address = db.Column(db.String(255), nullable=False)  # 배송 주소
    created_at = db.Column(db.DateTime, default=db.func.now())  # 주문 생성 시간

class OrderDetails(db.Model):
    __tablename__ = 'order_details'
    order_details_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 주문 상세 ID
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id', ondelete='CASCADE'), nullable=False)  # 주문 ID 참조
    book_title = db.Column(db.String(255), nullable=False)  # 책 제목
    author = db.Column(db.String(255))  # 저자
    library = db.Column(db.String(255))  # 소장 도서관
    image_url = db.Column(db.String(255))  # 이미지 URL
    loan_status = db.Column(db.String(50), default="배송중")  # 대출 상태 (대출중, 배달중, 수거중, 반납완료)

# 데이터베이스 테이블 생성
with app.app_context():
    db.create_all()
    # create_all은 기존 테이블에 열을 추가하지 않으므로, 예전에 만든 likes_record에는 직접 추가
    if 'created_at' not in [c['name'] for c in db.inspect(db.engine).get_columns('likes_record')]:
        with db.engine.begin() as conn:
            conn.execute(db.text("ALTER TABLE likes_record ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP"))


#### 게임 요소: 포인트·연속 활동·배지 지급
def day_range(d):
    start = datetime.combine(d, datetime.min.time())
    return start, start + timedelta(days=1)

def total_points(user_id):
    return int(db.session.query(func.coalesce(func.sum(PointEvent.points), 0)).filter(PointEvent.user_id == user_id).scalar())

def active_dates(user_id, until):
    """도서관을 방문했거나 독서 기록을 남긴 날짜들"""
    visits = db.session.query(func.date(LibraryVisit.visited_at)).filter(
        LibraryVisit.user_id == user_id, LibraryVisit.visited_at <= until).distinct()
    records = db.session.query(func.date(UserRecord.visit_date)).filter(
        UserRecord.user_id == user_id, UserRecord.isbn != '', UserRecord.visit_date <= until).distinct()
    return {d for (d,) in visits} | {d for (d,) in records}

def badge_stats(user_id, until):
    """배지 조건 판단용 통계 (until 시점까지의 활동만)"""
    records = UserRecord.query.filter(UserRecord.user_id == user_id, UserRecord.isbn != '', UserRecord.visit_date <= until)
    visits = LibraryVisit.query.filter(LibraryVisit.user_id == user_id, LibraryVisit.visited_at <= until)
    return {
        "records": records.count(),
        "libraries": visits.with_entities(func.count(func.distinct(LibraryVisit.library_id))).scalar(),
        "streak": game.current_streak(active_dates(user_id, until), until.date()),
        "likes": LikesRecord.query.join(UserRecord, LikesRecord.record_id == UserRecord.record_id).filter(
            UserRecord.user_id == user_id, LikesRecord.created_at <= until).count(),
        "early_visits": visits.filter(func.hour(LibraryVisit.visited_at) < 9).count(),
        "night_records": records.filter(func.hour(UserRecord.visit_date) >= 22).count(),
        "orders": Order.query.filter(Order.user_id == user_id, Order.created_at <= until).count(),
    }

def apply_rules(user_id, kind, at, library_id=None, ref_id=None):
    """활동 하나(visit / record / like / order)에 포인트·연속 활동 보너스·배지를 지급한다.
    like는 공감을 받은 기록 작성자의 user_id로 호출한다. commit은 호출한 쪽에서 한다."""
    before = game.tier_for(total_points(user_id))
    rewards, notices, new_badges = [], [], []
    day_start, day_end = day_range(at.date())
    library = db.session.get(Library, library_id) if library_id else None

    def give(event_kind, points, label, event_library_id=library_id):
        db.session.add(PointEvent(user_id=user_id, library_id=event_library_id, kind=event_kind, points=points,
                                  label=label, ref_id=ref_id, created_at=at))
        db.session.flush()
        rewards.append({"label": label, "points": points})

    def has_event(event_kind, today_only=True, same_library=True):
        q = PointEvent.query.filter(PointEvent.user_id == user_id, PointEvent.kind == event_kind)
        if same_library:
            q = q.filter(PointEvent.library_id == library_id)
        if today_only:
            q = q.filter(PointEvent.created_at >= day_start, PointEvent.created_at < day_end)
        return q.first() is not None

    if kind == 'visit':
        if has_event('visit'):
            notices.append("오늘은 이미 이 도서관의 방문 포인트를 받았어요.")
        else:
            give('visit', game.VISIT_POINTS, f"{library.library_name} 방문")
        if not has_event('explore', today_only=False):
            give('explore', game.EXPLORE_POINTS, f"새 도서관 탐험: {library.library_name}")
    elif kind == 'record':
        today_records = PointEvent.query.filter(PointEvent.user_id == user_id, PointEvent.kind == 'record',
                                                PointEvent.created_at >= day_start, PointEvent.created_at < day_end).count()
        if today_records < game.RECORD_DAILY_LIMIT:
            give('record', game.RECORD_POINTS, "독서 기록")
        else:
            notices.append(f"독서 기록 포인트는 하루 {game.RECORD_DAILY_LIMIT}개까지 받을 수 있어요.")
    elif kind == 'like':
        give('like', game.LIKE_RECEIVED_POINTS, "받은 공감")

    # 연속 활동 보너스 (방문·기록만 활동으로 인정, 하루 한 번)
    if kind in ('visit', 'record'):
        streak = game.streak_length(active_dates(user_id, at), at.date())
        bonus = game.streak_bonus(streak)
        if bonus and not has_event('streak', same_library=False):
            give('streak', bonus, f"🔥 {streak}일 연속 활동", event_library_id=None)

    owned = {b.badge_code for b in UserBadge.query.filter_by(user_id=user_id)}
    for badge in game.badges_to_award(badge_stats(user_id, at), owned):
        db.session.add(UserBadge(user_id=user_id, badge_code=badge["code"], earned_at=at))
        give('badge', game.BADGE_POINTS, f"배지 획득: {badge['name']}", event_library_id=None)
        new_badges.append({"code": badge["code"], "name": badge["name"], "desc": badge["desc"]})

    points = total_points(user_id)
    after = game.tier_for(points)
    return {
        "rewards": rewards,
        "notices": notices,
        "new_badges": new_badges,
        "tier_up": after if after["rank"] > before["rank"] else None,
        "tier": after,
        "total_points": points,
    }

def rebuild_points():
    """모든 활동을 시간 순서대로 다시 돌려 포인트·배지를 처음부터 계산한다."""
    # 예전 방식의 '방문 기록'(ISBN 없는 독서 기록)은 방문 테이블로 대체되었으므로 삭제
    removed = UserRecord.query.filter(UserRecord.isbn == '').delete()
    # 방문 기록이 없는 독서 기록은 그날 그 도서관에 방문한 것으로 채운다
    added = 0
    for record in UserRecord.query.all():
        start, _ = day_range(record.visit_date.date())
        visited = LibraryVisit.query.filter(
            LibraryVisit.user_id == record.user_id, LibraryVisit.library_id == record.library_id,
            LibraryVisit.visited_at >= start, LibraryVisit.visited_at <= record.visit_date).first()
        if not visited:
            db.session.add(LibraryVisit(user_id=record.user_id, library_id=record.library_id, method='backfill',
                                        visited_at=record.visit_date - timedelta(minutes=1)))
            added += 1
    PointEvent.query.delete()
    UserBadge.query.delete()
    db.session.commit()

    activities = [(v.visited_at, 0, v.visit_id, v.user_id, 'visit', v.library_id) for v in LibraryVisit.query.all()]
    activities += [(r.visit_date, 1, r.record_id, r.user_id, 'record', r.library_id) for r in UserRecord.query.all()]
    activities += [(like.created_at, 2, like.like_id, record.user_id, 'like', record.library_id)
                   for like, record in db.session.query(LikesRecord, UserRecord).join(
                       UserRecord, LikesRecord.record_id == UserRecord.record_id)]
    activities += [(o.created_at, 3, o.order_id, o.user_id, 'order', None) for o in Order.query.all()]
    activities.sort(key=lambda a: (a[0], a[1], a[2]))
    for at, _, ref_id, user_id, kind, library_id in activities:
        apply_rules(user_id, kind, at, library_id, ref_id)
    db.session.commit()
    return {"removed_old_visit_records": removed, "backfilled_visits": added, "activities": len(activities),
            "events": PointEvent.query.count(), "badges": UserBadge.query.count()}

@app.cli.command('rebuild-points')
def rebuild_points_command():
    """flask --app app rebuild-points"""
    print(rebuild_points())


#### 게임 요소: 시즌·랭킹 조회
def season_library_points(start, end):
    rows = db.session.query(PointEvent.library_id, func.sum(PointEvent.points)).filter(
        PointEvent.library_id.isnot(None), PointEvent.created_at >= start, PointEvent.created_at < end
    ).group_by(PointEvent.library_id).all()
    return {library_id: int(points) for library_id, points in rows}

def season_ranking(library_id, start, end):
    """[(user_id, 시즌 포인트)] 높은 순"""
    total = func.sum(PointEvent.points)
    rows = db.session.query(PointEvent.user_id, total).filter(
        PointEvent.library_id == library_id, PointEvent.created_at >= start, PointEvent.created_at < end
    ).group_by(PointEvent.user_id).order_by(desc(total), PointEvent.user_id).all()
    return [(user_id, int(points)) for user_id, points in rows]

def user_totals(user_ids):
    rows = db.session.query(PointEvent.user_id, func.sum(PointEvent.points)).filter(
        PointEvent.user_id.in_(user_ids)).group_by(PointEvent.user_id).all()
    return {user_id: int(points) for user_id, points in rows}

def past_champions(library_id, seasons=6):
    """이 도서관의 지난 시즌 1위 (최근 순)"""
    first_event = db.session.query(func.min(PointEvent.created_at)).filter(PointEvent.library_id == library_id).scalar()
    champions = []
    start, _ = game.season_range(date.today())
    for _ in range(seasons):
        start = game.previous_season_start(start)
        if not first_event or start < game.season_range(first_event)[0]:
            break
        ranking = season_ranking(library_id, start, game.season_range(start)[1])
        if ranking:
            user = db.session.get(User, ranking[0][0])
            champions.append({"season": game.season_label(start), "id": user.id, "user_id": user.user_id,
                              "points": ranking[0][1]})
    return champions

def profile_summary(user_id):
    """화면 상단 칩 등에 쓰는 요약 (티어·포인트·연속 활동)"""
    now = datetime.now()
    dates = active_dates(user_id, now)
    points = total_points(user_id)
    return {"total_points": points, "tier": game.tier_for(points),
            "streak": game.current_streak(dates, now.date()), "active_today": now.date() in dates}


#### ISBN 13자리 추출 -> 카카오 책 검색 API
KAKAO_REST_API_KEY = os.environ['KAKAO_REST_API_KEY']

book_info_cache = {}  # 게시판·랭킹에서 같은 책을 반복 조회하지 않도록 성공한 결과만 저장

# ISBN 인식 및 책 정보 조회 함수
def get_book_info(isbn):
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

# 바코드 인식 함수
def extract_isbn_from_image(image):
    barcodes = decode(image)
    for barcode in barcodes:
        barcode_data = barcode.data.decode('utf-8')
        barcode_type = barcode.type
        if barcode_type == 'EAN13' and len(barcode_data) == 13:
            return barcode_data
    return None

@app.route('/scan-barcode', methods=['POST'])
def scan_barcode():
    # 업로드된 이미지 파일 처리
    data = request.get_json()
    image_data = data.get('image')
    if not image_data:
        return jsonify({"error": "이미지가 제공되지 않았습니다."}), 400

    # Base64 이미지를 OpenCV로 디코딩
    image_data = image_data.split(",")[1]
    npimg = np.frombuffer(base64.b64decode(image_data), np.uint8)
    img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    # --- 캡처된 이미지 저장 --- 
    capture_path = "captured_barcode_image.jpg"
    cv2.imwrite(capture_path, img)
    print(f"이미지 저장 완료: {capture_path}")

    # ISBN 추출
    isbn = extract_isbn_from_image(img)
    print("인식된 ISBN:", isbn)  # 디버깅용 출력
    if isbn:
        book_info = get_book_info(isbn)
        print("카카오 API 응답:", book_info)  # 디버깅용 출력
        if book_info:
            # 책 정보를 HTML로 렌더링
            rendered_html = render_template('bookInfo.html', book_info=book_info)
            return jsonify({"book_info": book_info, "html": rendered_html})
        else:
            return jsonify({"error": "책 정보를 찾을 수 없습니다."}), 404
    else:
        return jsonify({"error": "ISBN을 인식하지 못했습니다."}), 400

# ISBN 직접 입력 라우트
@app.route('/submit-isbn', methods=['POST'])
def submit_isbn():
    isbn = request.form.get("isbn")
    if not isbn:
        return render_template("insertisbn.html", error="ISBN을 입력해주세요.")

    # ISBN으로 책 정보 조회
    book_info = get_book_info(isbn)
    if book_info:
        return render_template("bookInfo.html", book_info=book_info)
    else:
        return render_template("insertbookinfo.html", error="책 정보를 찾을 수 없습니다.\n도서 정보를 입력해주세요.")



#### Tesseract ocr - 도서관 이름 스캔
# Tesseract 설치 경로 설정
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# 도서관 이름 리스트
library_names = [
    "국립창원대도서관", "경남대표도서관", "상남도서관", "성산도서관",
    "진해도서관", "진해기적의도서관", "동부도서관", "마산회원도서관", "최윤덕도서관",
    "내서도서관", "고향의봄도서관", "중리초등복합시설도서관", "명곡도서관", "마산합포도서관",
    "창원중앙도서관", "의창도서관", "창원시립도서관"
]

# 텍스트 정규화 함수
def normalize_text(text):
    text = re.sub(r'[^가-힣\s]', '', text)
    return text.replace(" ", "").strip()

# 유사한 도서관 이름 찾기 함수
def find_closest_library_name(normalized_text, threshold=0.6):
    closest_match = None
    highest_similarity = 0
    for name in library_names:
        similarity = difflib.SequenceMatcher(None, normalized_text, name).ratio()
        if similarity > highest_similarity and similarity >= threshold:
            highest_similarity = similarity
            closest_match = name
    return closest_match

# 이미지 전처리 함수
def preprocess_image(image):
    # 노이즈 제거 및 블러링
    blurred = cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)
    # 그레이스케일 변환
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    # 이진화 (Thresholding)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


# 도서관 이름 추출 함수
def extract_library_name(image):
    # 이미지 전처리
    processed_image = preprocess_image(image)
    # 전처리된 이미지를 PIL 이미지로 변환
    pil_img = Image.fromarray(processed_image)
    # OCR로 텍스트 추출 (한국어 인식)
    text = pytesseract.image_to_string(pil_img, lang='kor', config='--psm 6')
    print(f"인식된 텍스트: {text}")
    
    # 텍스트 정규화
    normalized_text = normalize_text(text)
    print(f"정규화된 텍스트: {normalized_text}")
    
    # 유사한 도서관 이름 찾기
    detected_library = find_closest_library_name(normalized_text)
    
    if detected_library:
        print(f"인식된 도서관 이름: {detected_library}")
        return detected_library
    else:
        print("도서관 이름을 인식할 수 없습니다.")
        return None


@app.route('/scan-library', methods=['POST'])
def scan_library():
    # 클라이언트에서 전송된 데이터 확인
    data = request.get_json()
    if not data or 'image' not in data:
        return jsonify({"error": "이미지가 전송되지 않았습니다."}), 400

    try:
        # Base64 이미지를 디코딩하여 OpenCV 이미지로 변환
        base64_string = data['image'].split(',')[1]
        image_data = np.frombuffer(base64.b64decode(base64_string), np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)

        # --- 디버깅: 캡처된 이미지를 서버에 저장 ---
        cv2.imwrite("captured_image.jpg", image)  # 캡처된 이미지를 저장하여 확인
        print("이미지 저장 완료: captured_image.jpg")

        # 도서관 이름 추출
        library_name = extract_library_name(image)
        if library_name=="의창도서관" or library_name=="창원시립도서관":
            library_name="창원중앙도서관"
        if library_name:
            return jsonify({"library_name": library_name}), 200
        else:
            return jsonify({"error": "도서관 이름을 인식하지 못했습니다."}), 400

    except Exception as e:
        print(f"도서관 이름 추출 중 오류 발생: {str(e)}")
        return jsonify({"error": "서버 오류가 발생했습니다."}), 500


#### 도서관 혼잡도, 방문 유저 채크인
# 도서관 위치 데이터
LIBRARY_POSITIONS = [
    {"position": {"lat": 35.2460769, "lng": 128.6910017}, "content": "국립창원대도서관"},
    {"position": {"lat": 35.249278, "lng": 128.682592}, "content": "경남대표도서관"},
    {"position": {"lat": 35.2138254, "lng": 128.6953575}, "content": "상남도서관"},
    {"position": {"lat": 35.2021394, "lng": 128.7077471}, "content": "성산도서관"},
    {"position": {"lat": 35.2334942, "lng": 128.6790201}, "content": "창원중앙도서관"},
    {"position": {"lat": 35.1524669, "lng": 128.6675415}, "content": "진해도서관"},
    {"position": {"lat": 35.1561894, "lng": 128.7063156}, "content": "진해기적의도서관"},
    {"position": {"lat": 35.1000314, "lng": 128.8171678}, "content": "동부도서관"},
    {"position": {"lat": 35.2246279, "lng": 128.573569}, "content": "마산회원도서관"},
    {"position": {"lat": 35.2327253, "lng": 128.5012807}, "content": "내서도서관"},
    {"position": {"lat": 35.3227295, "lng": 128.5798893}, "content": "최윤덕도서관"},
    {"position": {"lat": 35.2566599, "lng": 128.6184846}, "content": "고향의봄도서관"},
    {"position": {"lat": 35.2556674, "lng": 128.5202443}, "content": "중리초등복합시설도서관"},
    {"position": {"lat": 35.25321, "lng": 128.6484426}, "content": "명곡도서관"},
    {"position": {"lat": 35.183104, "lng": 128.5628597}, "content": "마산합포도서관"},
]

# 사용자 위치 데이터 (user_id와 함께 관리)
user_locations = {}
LOCATION_TTL = timedelta(minutes=10)  # 이 시간 동안 위치 보고가 없으면 도서관을 떠난 것으로 본다

@app.route('/check-congestion', methods=['POST'])
def check_congestion():
    data = request.get_json()
    user_lat = data.get('lat')
    user_lng = data.get('lng')
    user_id = data.get('user_id')  # 고유 사용자 ID
    library_name = data.get('library_name')  # 필터링할 도서관 이름

    if not user_lat or not user_lng or not user_id:
        return jsonify({"error": "위치 정보와 사용자 ID가 제공되지 않았습니다."}), 400

    # 사용자 위치 업데이트 후 오래된 위치 정리
    now = datetime.now()
    user_locations[user_id] = {"lat": user_lat, "lng": user_lng, "seen": now}
    for uid in [uid for uid, loc in user_locations.items() if now - loc["seen"] > LOCATION_TTL]:
        del user_locations[uid]

    # 특정 도서관 혼잡도 계산
    congestion_data = []

    for library in LIBRARY_POSITIONS:
        if library_name and library['content'] != library_name:
            continue  # 필터링된 도서관이 아닌 경우 건너뛰기

        library_location = (library['position']['lat'], library['position']['lng'])
        nearby_users = 0

        # 도서관 범위 안에 있는 사용자 수 계산
        for user_location in user_locations.values():
            distance = geodesic((user_location['lat'], user_location['lng']), library_location).meters
            if distance <= 100:
                nearby_users += 1

        # 혼잡도 수준 결정
        if nearby_users > 50:
            congestion_level = "높음"
        elif nearby_users > 25:
            congestion_level = "보통"
        elif nearby_users >= 0:
            congestion_level = "쾌적"
        

        congestion_data.append({
            "name": library['content'],
            "nearby_users": nearby_users,
            "congestion_level": congestion_level
        })

    return jsonify(congestion_data)

# 도서관 방문 인증 (library.html에서 사진 인증 또는 직접 선택 후 호출)
@app.route('/api/visit', methods=['POST'])
def api_visit():
    data = request.get_json() or {}
    user_id = data.get('user_id')
    library_id = data.get('library_id')
    method = data.get('method', 'ocr')

    if not str(user_id).isdigit() or not db.session.get(User, int(user_id)):
        return jsonify({"error": "로그인이 필요합니다."}), 401
    if not db.session.get(Library, library_id):
        return jsonify({"error": "도서관 정보가 올바르지 않습니다."}), 400

    try:
        now = datetime.now()
        visit = LibraryVisit(user_id=int(user_id), library_id=library_id, method=method, visited_at=now)
        db.session.add(visit)
        db.session.flush()
        result = apply_rules(int(user_id), 'visit', now, library_id, visit.visit_id)
        db.session.commit()
        return jsonify(result), 200
    except Exception as e:
        db.session.rollback()
        print(f"방문 인증 중 오류: {e}")
        return jsonify({"error": "방문 인증 중 오류가 발생했습니다."}), 500


#### 회원가입, 로그인 데이터처리
# 회원가입 데이터 처리 라우트
@app.route('/join_done', methods=['POST'])
def join_done():
    data = request.get_json()  # JSON 데이터 받기
    username = data.get('username')  # 이름
    user_id = data.get('id')  # 아이디
    password = data.get('password')  # 비밀번호
    age = data.get('age')  # 나이
    email = data.get('email')  # 이메일

    # 데이터 검증
    if not username or not user_id or not password or not age or not email:
        return jsonify({"error": "모든 필드를 입력해야 합니다."}), 400

    try:
        # 사용자 데이터 추가
        new_user = User(username=username, id=user_id, password=password, age=age, email=email)
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "회원가입이 완료되었습니다."}), 201
    except Exception as e:
        db.session.rollback()
        print(f"Error occurred: {e}")
        return jsonify({"error": "회원가입에 실패했습니다."}), 500

# 로그인 처리
@app.route('/login_action', methods=['POST'])
def login_action():
    data = request.get_json()
    id = data.get('id')
    password = data.get('password')
    user_id = User.query.filter_by(id=id).first()

    print(data)  # 요청 데이터 확인
    
    # 입력값 검증
    if not id or not password:
        return jsonify({"error": "아이디와 비밀번호를 모두 입력하세요."}), 400

    try:
        # 데이터베이스에서 사용자 조회
        user = User.query.filter_by(id=id).first()
        if user and user.password == password:
            return jsonify({"message": "로그인 성공!","id": id, "user_id":user_id.user_id, "token": "example_token"}), 200
        else:
            return jsonify({"error": "아이디 또는 비밀번호가 잘못되었습니다."}), 401
    except Exception as e:
        print(f"Error occurred: {e}")
        return jsonify({"error": "서버 오류가 발생했습니다."}), 500

# 사용자 아이디 중복 확인
@app.route('/check_id_duplicate', methods=['POST'])
def check_id_duplicate():
    data = request.get_json()
    user_id = data.get('id')

    if not user_id:
        return jsonify({"error": "아이디를 입력해주세요."}), 400

    # 데이터베이스에서 해당 아이디가 존재하는지 확인
    user = User.query.filter_by(id=user_id).first()
    if user:
        return jsonify({"is_duplicate": True, "message": "이미 사용 중인 아이디입니다."}), 200
    else:
        return jsonify({"is_duplicate": False, "message": "사용 가능한 아이디입니다."}), 200


#### 독서기록 및 게시판 - contentwrite.html, board.html
# 사용자가 제출한 책 정보를 처리, 다음 페이지로 데이터를 전달
@app.route('/submit-bookinfo', methods=['POST'])
def submit_bookinfo():
    # POST 요청으로 전달된 데이터 받기
    isbn = request.form.get('isbn')
    title = request.form.get('title')
    author = request.form.get('author')
    publisher = request.form.get('publisher')

    # 데이터 확인 (디버그용 출력)
    print(f"ISBN: {isbn}")
    print(f"Title: {title}")
    print(f"Author: {author}")
    print(f"Publisher: {publisher}")

    # contentwrite.html로 데이터 전달
    return render_template('contentwrite.html', isbn=isbn, title=title, author=author, publisher=publisher)

# 책 정보와 이미지를 포함한 데이터를 받고 contentwrite.html로 전달
@app.route('/contentwrite', methods=['POST'])
def contentwrite():
    title = request.form.get('title')
    author = request.form.get('author')
    publisher = request.form.get('publisher')
    image = request.form.get('image')
    link = request.form.get('link')
    isbn = request.form.get('isbn')
    
    return render_template('contentwrite.html', title=title, author=author, publisher=publisher, image=image, link=link, isbn=isbn)
 
# 사용자 독서 기록 추가
@app.route('/user_records', methods=['POST'])
def add_user_record():
    data = request.get_json()
    if not data:
        return jsonify({"error": "요청 데이터가 비어 있습니다."}), 400
    print(data)  # 요청 데이터를 확인
    
    user_id = data.get('user_id')
    library_id = data.get('library_id')
    isbn = data.get('isbn')
    highlight = data.get('highlight', '')
    memo = data.get('memo', '')

    if not db.session.get(Library, library_id):
        return jsonify({"error": "도서관 인증을 먼저 해주세요."}), 400

    try:
        now = datetime.now()
        new_record = UserRecord(
            user_id=user_id,
            library_id=library_id,
            isbn=isbn,
            highlight=highlight,
            memo=memo,
            visit_date=now
        )
        db.session.add(new_record)
        db.session.flush()
        result = apply_rules(user_id, 'record', now, library_id, new_record.record_id)
        db.session.commit()

        return jsonify({
            "message": "독서 기록이 성공적으로 추가되었습니다.",
            "record_id": new_record.record_id,
            **result
        }), 201
        
    except Exception as e:
        db.session.rollback()
        print(f"Error occurred: {e}")
        return jsonify({"error": "독서 기록 추가에 실패했습니다."}), 500

# 독서 기록 목록 추출
@app.route('/board')
def board():
    
    # user_id 가져오기
    user_id = request.args.get('user_id')  # URL에서 user_id 가져오기
    if not user_id or not user_id.isdigit():
        return redirect('/login')

    # user_id로 user_record 테이블에서 해당 데이터 가져오기
    records = UserRecord.query.filter_by(user_id=user_id).all()
    records_data = [record.to_dict() for record in records]

    
    # 책 정보를 담을 리스트
    records_bookinfos_data = []

    # records_data를 순회하며 ISBN으로 책 정보 조회
    for record in records_data:
        isbn = record.get("isbn")
        
        if isbn:
            book_info = get_book_info(isbn)  # 카카오 API 호출
            if book_info:
                # 기존 기록 데이터와 책 정보를 병합하여 리스트에 추가
                record_with_info = {**record, **book_info}
                records_bookinfos_data.append(record_with_info)

            # user 테이블에서 user_id에 해당하는 사용자 정보 가져오기
    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return redirect('/')

    # 결과를 HTML로 렌더링
    return render_template('board.html', records_bookinfos_data=records_bookinfos_data, id=user.id,
                           owner_id=user.user_id, summary=profile_summary(user.user_id))


#### 독서기록 상세조회 및 수정
# 특정 독서 기록 상세 조회 - 10,11 나중에 통합
@app.route('/boardcontent10', methods=['GET'])
@app.route('/boardcontent11', methods=['GET'])
def board_content():
    """독서 기록 상세 (내 기록·다른 사람 기록 모두). 수정·삭제 버튼은 작성자에게만 보인다."""
    record_id = request.args.get('record_id')
    if not record_id:
        return jsonify({"error": "record_id가 제공되지 않았습니다."}), 400

    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "해당 record_id에 대한 데이터를 찾을 수 없습니다."}), 404

    book_info = get_book_info(record.isbn)
    if not book_info:
        return jsonify({"error": "해당 ISBN에 대한 책 정보를 찾을 수 없습니다."}), 404

    record_with_info = {**record.to_dict(), **book_info}
    writer = db.session.get(User, record.user_id)
    library = db.session.get(Library, record.library_id)
    return render_template('record_detail.html', record=record_with_info,
                           writer=writer.id if writer else None,
                           library_name=library.library_name if library else None)

@app.route('/boardupdate10')
def board_update():
    # 쿼리 파라미터에서 record_id 가져오기
    record_id = request.args.get('record_id')  # GET 요청에서는 request.args 사용

    if not record_id:
        return jsonify({"error": "record_id가 제공되지 않았습니다."}), 400

    # record_id로 user_record에서 데이터 가져오기
    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "해당 record_id에 대한 데이터를 찾을 수 없습니다."}), 404

        # ISBN으로 책 정보 조회
    book_info = get_book_info(record.isbn)
    if not book_info:
        return jsonify({"error": "해당 ISBN에 대한 책 정보를 찾을 수 없습니다."}), 404

    # record와 책 정보를 병합
    record_with_info = {
        **record.to_dict(),  # 기존 record 정보를 딕셔너리로 변환
        **book_info          # 책 정보 추가
    }

    # 결과를 HTML로 렌더링
    return render_template('boardupdate10.html', record=record_with_info)

# 독서기록 수정한거 업데이트
@app.route('/update_record/<int:record_id>', methods=['POST'])
def update_record(record_id):
    data = request.get_json()
    highlight = data.get('highlight')
    memo = data.get('memo')

    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "Record not found"}), 404

    record.highlight = highlight
    record.memo = memo
    db.session.commit()

    return jsonify({"message": "Record updated successfully"}), 200

# 독서기록 삭제
@app.route('/delete_record/<int:record_id>', methods=['DELETE'])
def delete_record(record_id):
    # 데이터베이스에서 해당 record_id의 데이터를 삭제
    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "Record not found"}), 404

    # 삭제 처리
    try:
        db.session.delete(record)
        db.session.commit()
        return jsonify({"message": "Record deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
    
#### 포인트·랭킹 기능
# 독서 공감(좋아요): 포인트는 공감을 받은 기록 작성자에게 간다
@app.route('/update_likes', methods=['POST'])
def update_likes():
    data = request.get_json() or {}
    record_id = data.get('record_id')
    user_id = data.get('user_id')

    if not record_id or not str(user_id).isdigit():
        return jsonify({"error": "로그인이 필요합니다."}), 400

    record = db.session.get(UserRecord, record_id)
    if not record:
        return jsonify({"error": "해당 기록을 찾을 수 없습니다."}), 404
    if record.user_id == int(user_id):
        return jsonify({"error": "내 기록에는 공감할 수 없어요."}), 400
    if LikesRecord.query.filter_by(user_id=user_id, record_id=record_id).first():
        return jsonify({"error": "이미 공감한 기록입니다."}), 400

    try:
        now = datetime.now()
        record.likes = (record.likes or 0) + 1
        like = LikesRecord(user_id=user_id, record_id=record_id, created_at=now)
        db.session.add(like)
        db.session.flush()
        apply_rules(record.user_id, 'like', now, record.library_id, like.like_id)
        db.session.commit()
        return jsonify({"message": f"공감했어요! 작성자에게 +{game.LIKE_RECEIVED_POINTS}P", "likes": record.likes}), 200
    except Exception as e:
        db.session.rollback()
        print(f"공감 처리 중 오류: {e}")
        return jsonify({"error": "공감 처리 중 오류가 발생했습니다."}), 500


#### 도서관별 시즌 랭킹 페이지 - rank.html
@app.route('/rank', methods=['GET'])
def rank_page():
    library_name = request.args.get('library')
    library = Library.query.filter_by(library_name=library_name).first() if library_name else None
    if not library:
        return jsonify({"error": "해당 도서관이 존재하지 않습니다."}), 404

    today = date.today()
    start, end = game.season_range(today)
    library_points = season_library_points(start, end).get(library.library_id, 0)

    ranking = season_ranking(library.library_id, start, end)
    users = {u.user_id: u for u in User.query.filter(User.user_id.in_([uid for uid, _ in ranking]))}
    totals = user_totals(list(users))
    rank_list = [{"rank": i + 1, "user_id": uid, "id": users[uid].id, "points": points,
                  "tier": game.tier_for(totals.get(uid, 0))}
                 for i, (uid, points) in enumerate(ranking)]

    # 이 도서관의 서평 (최근 순)
    records = UserRecord.query.filter(UserRecord.library_id == library.library_id, UserRecord.isbn != '') \
        .order_by(desc(UserRecord.visit_date)).all()
    writers = {u.user_id: u.id for u in User.query.filter(User.user_id.in_({r.user_id for r in records}))}
    reviews = []
    for record in records:
        book_info = get_book_info(record.isbn)
        if book_info:
            reviews.append({**record.to_dict(), **book_info, "id": writers.get(record.user_id)})

    # 로그인한 사용자의 이번 시즌 순위
    me = None
    user_id = request.args.get('user_id', type=int)
    user = db.session.get(User, user_id) if user_id else None
    if user:
        mine = next((r for r in rank_list if r["user_id"] == user_id), None)
        me = {"id": user.id, "user_id": user_id, "of": len(rank_list),
              "rank": mine["rank"] if mine else None,
              "points": mine["points"] if mine else 0,
              "gap": rank_list[mine["rank"] - 2]["points"] - mine["points"] if mine and mine["rank"] > 1 else None,
              **profile_summary(user_id)}

    return render_template(
        'rank.html',
        library_name=library.library_name,
        season_label=game.season_label(start),
        days_left=game.season_days_left(today),
        level=game.library_level(library_points),
        library_points=library_points,
        rank_list=rank_list,
        reviews=reviews,
        me=me,
        champions=past_champions(library.library_id),
    )


#### 내 정보 (티어·연속 활동·배지·포인트 내역) - profile.html
@app.route('/profile')
def profile_page():
    user_id = request.args.get('user_id', type=int)
    user = db.session.get(User, user_id) if user_id else None
    if not user:
        return redirect('/login')

    now = datetime.now()
    today = now.date()
    start, end = game.season_range(today)

    stats = badge_stats(user_id, now)
    owned = {b.badge_code: b.earned_at for b in UserBadge.query.filter_by(user_id=user_id)}
    badges = game.badge_progress(stats, owned)

    history = db.session.query(PointEvent, Library.library_name) \
        .outerjoin(Library, PointEvent.library_id == Library.library_id) \
        .filter(PointEvent.user_id == user_id) \
        .order_by(desc(PointEvent.created_at), desc(PointEvent.event_id)).limit(30).all()

    # 이번 시즌 내가 포인트를 쌓은 도서관별 순위
    standings = []
    my_library_ids = db.session.query(PointEvent.library_id).filter(
        PointEvent.user_id == user_id, PointEvent.library_id.isnot(None),
        PointEvent.created_at >= start, PointEvent.created_at < end).distinct()
    for (library_id,) in my_library_ids:
        ranking = season_ranking(library_id, start, end)
        position = next(i for i, (uid, _) in enumerate(ranking) if uid == user_id)
        standings.append({"library_name": db.session.get(Library, library_id).library_name,
                          "rank": position + 1, "of": len(ranking), "points": ranking[position][1]})
    standings.sort(key=lambda s: (s["rank"], -s["points"]))

    # 최근 5주 활동 달력 (일요일 시작)
    dates = active_dates(user_id, now)
    first_day = today - timedelta(days=(today.weekday() + 1) % 7 + 28)
    calendar = [{"date": d, "active": d in dates, "future": d > today, "today": d == today}
                for d in (first_day + timedelta(days=i) for i in range(35))]

    return render_template(
        'profile.html',
        user=user,
        summary=profile_summary(user_id),
        stats=stats,
        badges=badges,
        earned_count=len(owned),
        history=history,
        standings=standings,
        season_label=game.season_label(start),
        days_left=game.season_days_left(today),
        calendar=calendar,
        game=game,
    )

# 화면 상단 칩용 요약
@app.route('/api/me')
def api_me():
    user_id = request.args.get('user_id', type=int)
    if not user_id or not db.session.get(User, user_id):
        return jsonify({"error": "로그인이 필요합니다."}), 401
    return jsonify(profile_summary(user_id))


#### 지도 데이터: 도서관별 이번 시즌 포인트·레벨·1위
@app.route('/api/map', methods=['GET'])
def api_map():
    start, end = game.season_range(date.today())
    points = season_library_points(start, end)
    libraries_by_name = {l.library_name: l for l in Library.query.all()}
    result = []
    for item in LIBRARY_POSITIONS:
        library = libraries_by_name.get(item["content"])
        if not library:
            continue
        library_points = points.get(library.library_id, 0)
        ranking = season_ranking(library.library_id, start, end)
        result.append({
            **item,
            "points": library_points,
            "level": game.library_level(library_points)["level"],
            "top_user": db.session.get(User, ranking[0][0]).id if ranking else None,
        })
    return jsonify(result)


#### 도서관사업소 자료검색 웹크롤링
@app.route('/searchlibchangwon', methods=['GET', 'POST'])
def searchlibchangwon():
    if request.method == 'POST':
        search_query = request.form.get('search_query')  # 검색어
        selected_library = request.form.get('selected_library')  # 선택한 도서관

        # 디버깅: 입력값 출력
        print(f"검색어: {search_query}, 선택한 도서관: {selected_library}")

        if not search_query or not selected_library:
            return render_template('searchlibchangwon.html', error="검색어와 도서관을 모두 입력해주세요.")

        try:
            # 도서관사업소 통합검색 결과 페이지 직접 요청
            response = requests.get(
                "https://searchlib.changwon.go.kr/index.php",
                params={
                    "mod": "wdDataSearch",
                    "act": "searchIList",
                    "item": "total",
                    "word": search_query,
                    f"manageCode[{selected_library}]": selected_library,
                },
                timeout=20,
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # 검색 결과 추출
            books = []
            for book_div in soup.select('.list'):
                try:
                    title = book_div.select_one('.ico-bk a').get_text(strip=True)
                    author = book_div.select_one('li strong:contains("저자") + span').get_text(strip=True)
                    library = book_div.select_one('.blue').get_text(strip=True)
                    status = book_div.select_one('.using1, .using2, .nonone').get_text(strip=True)
                    img_tag = book_div.select_one('img')
                    img_url = img_tag['src'] if img_tag else '이미지 없음'
                    books.append({
                        "title": title,
                        "author": author,
                        "library": library,
                        "status": status,
                        "image_url": img_url
                    })
                except AttributeError as e:
                    print(f"검색 결과 추출 중 오류 발생: {e}")
                    continue

            return render_template('searchlibchangwon.html', books=books, search_query=search_query)

        except Exception as e:
            print(f"도서관 검색 중 오류: {e}")
            return render_template('searchlibchangwon.html', error="검색 중 오류가 발생했습니다.")

    return render_template('searchlibchangwon.html')

####책 주문
MAX_ORDER_BOOKS = 5  # 한 번에 신청 가능한 최대 권수 (searchlibchangwon.html의 MAX_BOOKS와 같게)

@app.route('/submit_order', methods=['POST'])
def submit_order():
    data = request.get_json()

    if not data or 'selected_books' not in data or 'address' not in data or 'user_id' not in data:
        return jsonify({"error": "유효한 데이터가 아닙니다.", "received_data": data}), 400

    selected_books = data['selected_books']
    address = data['address']
    user_id = data['user_id']  # 클라이언트에서 받은 user_id

    if len(selected_books) > MAX_ORDER_BOOKS:
        return jsonify({"error": f"한 번에 최대 {MAX_ORDER_BOOKS}권까지 신청할 수 있습니다."}), 400

    try:
        # 주문 저장
        new_order = Order(user_id=user_id, address=address, created_at=datetime.now())  # user_id를 저장
        db.session.add(new_order)
        db.session.flush()  # 주문 ID 생성 (책 저장 실패 시 주문도 함께 취소되도록 commit은 마지막에)

        # 주문 상세 저장
        for book in selected_books:
            book_data = json.loads(book)  # JSON 데이터를 Python dict로 변환
            new_order_detail = OrderDetails(
                order_id=new_order.order_id,
                book_title=book_data['title'],
                author=book_data.get('author', 'N/A'),
                library=book_data.get('library', 'N/A'),
                image_url=book_data.get('image_url', '')
            )
            db.session.add(new_order_detail)

        result = apply_rules(int(user_id), 'order', new_order.created_at, ref_id=new_order.order_id)  # 첫 배달 배지
        db.session.commit()
        return jsonify({"message": "주문이 완료되었습니다.", "order_id": new_order.order_id, **result}), 201

    except Exception as e:
        db.session.rollback()
        print(f"Error saving order: {e}")
        return jsonify({"error": "주문 저장 중 오류가 발생했습니다."}), 500

#주문내역
@app.route('/get_orders', methods=['GET'])
def get_orders():
    user_id = request.args.get('user_id')  # 클라이언트에서 전달된 user_id 가져오기

    if not user_id:
        return jsonify({"error": "로그인이 필요합니다."}), 400

    try:
        # `orders` 테이블에서 해당 사용자의 주문만 조회
        orders = Order.query.filter_by(user_id=user_id).all()
        result = []

        for order in orders:
            # 해당 주문 ID의 세부 정보를 `order_details`에서 가져옴
            order_details = OrderDetails.query.filter_by(order_id=order.order_id).all()
            books = [
                {
                    "order_details_id": detail.order_details_id,
                    "title": detail.book_title,
                    "author": detail.author,
                    "library": detail.library,
                    "image_url": detail.image_url,
                    "loan_status": detail.loan_status
                }
                for detail in order_details
            ]

            # `orders`와 `order_details` 정보를 합침
            result.append({
                "order_id": order.order_id,
                "user_id": order.user_id,
                "address": order.address,
                "created_at": order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                "books": books,
            })

        return jsonify({"orders": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/return_request', methods=['POST'])
def return_request():
    data = request.get_json()
    order_details_id = data.get('order_details_id')

    if not order_details_id:
        return jsonify({"error": "order_details_id가 필요합니다."}), 400

    # 숫자로 변환하여 검색
    try:
        order_details_id = int(order_details_id)  
    except ValueError:
        return jsonify({"error": "유효한 order_details_id가 아닙니다."}), 400

    # 주문 상세 레코드 조회
    order_detail = OrderDetails.query.filter_by(order_details_id=order_details_id).first()
    if not order_detail:
        return jsonify({"error": "해당 주문 상세 정보를 찾을 수 없습니다."}), 404

    # 대출 상태를 "수거중"으로 변경
    order_detail.loan_status = "수거중"
    db.session.commit()

    return jsonify({"message": "반납 신청이 완료되었습니다.", "loan_status": order_detail.loan_status}), 200


#### 화면 라우트
# HTML 렌더링
@app.route('/')
def index():
    return render_template('home.html')

# 로그인 화면 라우트
@app.route('/login')
def login():
    return render_template('login.html')

# 회원가입 화면 라우트
@app.route('/join')
def join():
    return render_template('join.html')

# /독서 기록 
@app.route('/barcode')
def barcode():
    return render_template('barcode.html')

# HTML 렌더링 라우트
@app.route('/library')
def library_page():
    return render_template('library.html')

# HTML 렌더링 라우트
@app.route('/insertisbn')
def insertisbn():
    return render_template('insertisbn.html')

# 도서관 사업소 웹크롤링링 기능
@app.route('/searchlibchangwon')
def searchlib():
    return render_template('searchlibchangwon.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5500, debug=True)
