"""테스트 공통 준비: 실제 DB와 API 대신 메모리 DB와 가짜 키를 쓴다."""
import os
import sys
from unittest.mock import MagicMock

import pytest
from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["pyzbar"] = sys.modules["pyzbar.pyzbar"] = MagicMock()  # 바코드 인식용 시스템 라이브러리 없이도 돌게
os.environ["KAKAO_REST_API_KEY"] = "test"
os.environ["GROQ_API_KEY"] = "test"

import models as m  # noqa: E402
from routes import recap as recap_routes  # noqa: E402


@pytest.fixture
def app():
    app = Flask(__name__, template_folder="../templates")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
    m.db.init_app(app)
    app.register_blueprint(recap_routes.bp)
    with app.app_context():
        m.db.create_all()
        for n in (1, 2):
            m.db.session.add(m.User(user_id=n, username=f"이름{n}", id=f"login{n}", password="x", age=20, email=f"{n}@example.com"))
        m.db.session.add(m.Library(library_id=1, library_name="성산도서관"))
        m.db.session.add(m.Library(library_id=2, library_name="상남도서관"))
        m.db.session.commit()
        yield app
        m.db.session.remove()
