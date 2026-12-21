"""MySQL의 데이터를 Postgres로 한 번 옮기는 스크립트 (MySQL → Supabase 전환용)

사용법 (capston_design 폴더에서):
    pip install pymysql
    set SOURCE_DATABASE_URL=mysql+pymysql://USER:PASSWORD@127.0.0.1:3306/delivery_library
    python migrate_mysql_to_postgres.py

- 옮겨 받을 곳(Postgres)은 .env의 DATABASE_URL이다. 앱이 켜질 때처럼 빈 테이블을 먼저 만든다.
- 받을 곳 테이블에 이미 데이터가 있으면 아무것도 하지 않고 멈춘다.
- MySQL은 읽기만 하므로 원본은 그대로 남는다.
"""
import os
import sys

from sqlalchemy import create_engine, inspect, select, text

from app import app
from models import db

CHUNK = 1000


def main():
    source_url = os.environ.get('SOURCE_DATABASE_URL')
    if not source_url:
        sys.exit("SOURCE_DATABASE_URL(옮겨 올 MySQL 주소)을 환경 변수로 지정하세요.")
    if not os.environ['DATABASE_URL'].startswith('postgresql'):
        sys.exit("DATABASE_URL이 Postgres 주소가 아닙니다. 옮겨 받을 곳을 확인하세요.")

    source = create_engine(source_url)
    source_tables = set(inspect(source).get_table_names())

    with app.app_context():
        target = db.engine
        tables = db.metadata.sorted_tables  # 외래 키 순서대로 (부모 테이블 먼저)

        filled = [t.name for t in tables if t.name in inspect(target).get_table_names()
                  and target.connect().execute(select(t).limit(1)).first()]
        if filled:
            sys.exit(f"받을 곳에 이미 데이터가 있습니다: {', '.join(filled)}")

        with source.connect() as src, target.begin() as dst:
            for table in tables:
                if table.name not in source_tables:
                    print(f"{table.name}: 원본에 없어 건너뜀")
                    continue
                # 원본에 있는 열만 옮긴다 (원본이 예전 구조여도 동작)
                source_cols = {c['name'] for c in inspect(source).get_columns(table.name)}
                columns = [c for c in table.columns if c.name in source_cols]
                total = 0
                result = src.execute(select(*columns))
                while rows := result.fetchmany(CHUNK):
                    dst.execute(table.insert(), [dict(zip([c.name for c in columns], row)) for row in rows])
                    total += len(rows)
                print(f"{table.name}: {total}행")

            # id를 직접 넣었으니 다음 새 행이 이어지도록 번호표(시퀀스)를 맞춘다
            for table in tables:
                pk = list(table.primary_key.columns)
                if len(pk) == 1 and pk[0].autoincrement is not False and pk[0].type.python_type is int:
                    dst.execute(text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', '{pk[0].name}'), "
                        f"COALESCE((SELECT MAX({pk[0].name}) FROM {table.name}), 1))"))
    print("완료")


if __name__ == '__main__':
    main()
