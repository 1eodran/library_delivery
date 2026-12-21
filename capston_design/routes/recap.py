"""월간 리캡 화면과 API"""
from flask import Blueprint, jsonify, redirect, render_template, request

from models import db, User
from recap import get_recap, parse_month

bp = Blueprint('recap', __name__)


@bp.route('/recap')
def recap_page():
    """리캡 화면. 내용은 화면이 열린 뒤 /api/recap으로 받는다 (처음 만들 때 몇 초 걸림)."""
    start = parse_month(request.args.get('month'))
    if not start:
        return redirect('/')
    return render_template('recap.html', month=start.strftime('%Y-%m'), month_number=start.month)


@bp.route('/api/recap', methods=['POST'])
def api_recap():
    data = request.get_json() or {}
    start = parse_month(data.get('month'))
    if not start:
        return jsonify({"error": "끝난 달의 리캡만 볼 수 있어요."}), 400
    user_id = data.get('user_id')
    user = db.session.get(User, int(user_id)) if str(user_id).isdigit() else None
    if not user:
        return jsonify({"error": "로그인이 필요합니다."}), 401
    return jsonify(get_recap(user.user_id, start))
