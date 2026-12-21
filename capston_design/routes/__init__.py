"""화면·API 주소 모음. 기능별 Blueprint를 앱에 등록한다."""
from routes import auth, delivery, pages, rank, recap, records, visit


def register_blueprints(app):
    for module in (pages, auth, records, visit, rank, recap, delivery):
        app.register_blueprint(module.bp)
