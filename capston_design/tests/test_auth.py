"""회원가입·로그인: 비밀번호를 원문으로 저장하거나 로그에 남기지 않는지 확인"""
import pytest

import models as m
from routes import auth

NEW = {"username": "새이름", "id": "newuser", "password": "pass-1234", "age": 25, "email": "new@example.com"}


@pytest.fixture
def client(app):
    app.register_blueprint(auth.bp)
    return app.test_client()


def test_join_stores_hash_and_login_works(client, capsys):
    assert client.post("/join_done", json=NEW).status_code == 201
    assert "pass-1234" not in m.User.query.filter_by(id="newuser").first().password

    assert client.post("/login_action", json={"id": "newuser", "password": "pass-1234"}).status_code == 200
    assert client.post("/login_action", json={"id": "newuser", "password": "wrong"}).status_code == 401
    assert client.post("/login_action", json={"id": "nobody", "password": "pass-1234"}).status_code == 401
    assert "pass-1234" not in capsys.readouterr().out


def test_old_plain_passwords_are_hashed_once(client):
    m.hash_plain_passwords()  # conftest의 login1·login2는 비밀번호가 원문 "x"
    hashed = m.User.query.filter_by(id="login1").first().password
    assert hashed != "x"
    assert client.post("/login_action", json={"id": "login1", "password": "x"}).status_code == 200

    m.hash_plain_passwords()  # 서버를 다시 켜도 그대로
    assert m.User.query.filter_by(id="login1").first().password == hashed
