"""데이터 없이 화면만 여는 주소"""
from flask import Blueprint, render_template

bp = Blueprint('pages', __name__)


@bp.route('/')
def index():
    return render_template('home.html')


@bp.route('/login')
def login():
    return render_template('login.html')


@bp.route('/join')
def join():
    return render_template('join.html')


@bp.route('/barcode')
def barcode():
    """책 바코드 촬영"""
    return render_template('barcode.html')


@bp.route('/library')
def library_page():
    """도서관 방문 인증 (간판 촬영)"""
    return render_template('library.html')


@bp.route('/insertisbn')
def insertisbn():
    """ISBN 직접 입력"""
    return render_template('insertisbn.html')
