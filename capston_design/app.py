"""배달도서관 Flask 앱: 설정, DB 연결, 주소 등록, 실행

    python app.py                       서버 실행 (http://localhost:5500)
    flask --app app rebuild-points      점수 규칙을 바꾼 뒤 포인트·배지 다시 계산
"""
import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

load_dotenv()  # .env의 DATABASE_URL, KAKAO_REST_API_KEY (아래 import보다 먼저)

from models import db, init_db  # noqa: E402
from points import rebuild_points  # noqa: E402
from routes import register_blueprints  # noqa: E402

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
with app.app_context():
    init_db()

register_blueprints(app)


@app.cli.command('rebuild-points')
def rebuild_points_command():
    """flask --app app rebuild-points"""
    print(rebuild_points())


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5500, debug=True)
