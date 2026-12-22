"""회원가입·로그인"""
from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, User

bp = Blueprint('auth', __name__)


@bp.route('/join_done', methods=['POST'])
def join_done():
    data = request.get_json()
    username = data.get('username')
    user_id = data.get('id')
    password = data.get('password')
    age = data.get('age')
    email = data.get('email')

    if not username or not user_id or not password or not age or not email:
        return jsonify({"error": "모든 필드를 입력해야 합니다."}), 400

    try:
        new_user = User(username=username, id=user_id, password=generate_password_hash(password), age=age, email=email)
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "회원가입이 완료되었습니다."}), 201
    except Exception as e:
        db.session.rollback()
        print(f"Error occurred: {e}")
        return jsonify({"error": "회원가입에 실패했습니다."}), 500


@bp.route('/login_action', methods=['POST'])
def login_action():
    """성공하면 아이디·내부 번호(user_id)·토큰을 돌려주고, 화면은 sessionStorage에 저장한다."""
    data = request.get_json()
    id = data.get('id')
    password = data.get('password')
    user_id = User.query.filter_by(id=id).first()

    if not id or not password:
        return jsonify({"error": "아이디와 비밀번호를 모두 입력하세요."}), 400

    try:
        user = User.query.filter_by(id=id).first()
        if user and check_password_hash(user.password, password):
            return jsonify({"message": "로그인 성공!","id": id, "user_id":user_id.user_id, "token": "example_token"}), 200
        else:
            return jsonify({"error": "아이디 또는 비밀번호가 잘못되었습니다."}), 401
    except Exception as e:
        print(f"Error occurred: {e}")
        return jsonify({"error": "서버 오류가 발생했습니다."}), 500


@bp.route('/check_id_duplicate', methods=['POST'])
def check_id_duplicate():
    data = request.get_json()
    user_id = data.get('id')

    if not user_id:
        return jsonify({"error": "아이디를 입력해주세요."}), 400

    user = User.query.filter_by(id=user_id).first()
    if user:
        return jsonify({"is_duplicate": True, "message": "이미 사용 중인 아이디입니다."}), 200
    else:
        return jsonify({"is_duplicate": False, "message": "사용 가능한 아이디입니다."}), 200
