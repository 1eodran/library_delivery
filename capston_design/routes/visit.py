"""도서관 방문: 간판 사진 인식, 방문 인증(포인트), 혼잡도"""
import base64
from datetime import datetime, timedelta

import cv2
import numpy as np
from flask import Blueprint, jsonify, request
from geopy.distance import geodesic

from libraries import LIBRARY_POSITIONS
from models import db, User, Library, LibraryVisit
from points import apply_rules
from scan import extract_library_name

bp = Blueprint('visit', __name__)


@bp.route('/scan-library', methods=['POST'])
def scan_library():
    """도서관 간판 사진(Base64)에서 도서관 이름을 찾는다."""
    data = request.get_json()
    if not data or 'image' not in data:
        return jsonify({"error": "이미지가 전송되지 않았습니다."}), 400

    try:
        base64_string = data['image'].split(',')[1]
        image_data = np.frombuffer(base64.b64decode(base64_string), np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)

        # 인식이 안 될 때 확인할 수 있도록 마지막으로 찍은 사진을 남긴다
        cv2.imwrite("captured_image.jpg", image)
        print("이미지 저장 완료: captured_image.jpg")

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


@bp.route('/api/visit', methods=['POST'])
def api_visit():
    """방문 인증 저장 + 포인트 지급 (library.html에서 사진 인증 또는 직접 선택 후 호출)"""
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


# ---------- 혼잡도 ----------
# 사용자들이 보낸 최근 위치로 도서관 100m 안의 인원을 센다. 위치는 메모리에만 둔다.

user_locations = {}  # user_id -> {lat, lng, seen}
LOCATION_TTL = timedelta(minutes=10)  # 이 시간 동안 위치 보고가 없으면 도서관을 떠난 것으로 본다


@bp.route('/check-congestion', methods=['POST'])
def check_congestion():
    data = request.get_json()
    user_lat = data.get('lat')
    user_lng = data.get('lng')
    user_id = data.get('user_id')
    library_name = data.get('library_name')  # 있으면 이 도서관만

    if not user_lat or not user_lng or not user_id:
        return jsonify({"error": "위치 정보와 사용자 ID가 제공되지 않았습니다."}), 400

    # 내 위치를 갱신하고 오래된 위치는 지운다
    now = datetime.now()
    user_locations[user_id] = {"lat": user_lat, "lng": user_lng, "seen": now}
    for uid in [uid for uid, loc in user_locations.items() if now - loc["seen"] > LOCATION_TTL]:
        del user_locations[uid]

    congestion_data = []

    for library in LIBRARY_POSITIONS:
        if library_name and library['content'] != library_name:
            continue

        library_location = (library['position']['lat'], library['position']['lng'])
        nearby_users = 0

        for user_location in user_locations.values():
            distance = geodesic((user_location['lat'], user_location['lng']), library_location).meters
            if distance <= 100:
                nearby_users += 1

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
