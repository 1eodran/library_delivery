"""테스트 사용자(user02~user30)와 활동 데이터 생성

사용법 (capston_design 폴더에서):
    python seed_test_data.py                    # user02~user30 생성 (이미 있으면 중단)
    python seed_test_data.py --reset            # user02~user30을 지우고 다시 생성
    python seed_test_data.py --from 31 --to 60 --boost 2.5 --focus 2
        # user31~user60 추가. --boost: 이번 달 활동 배율, --focus: 인기 도서관 쏠림 정도(클수록 몇 곳에 몰림)

비밀번호는 아이디와 같다 (예: user02 / user02).
두 달 전 1일부터 지금까지 방문·독서 기록·공감·도서배달 주문을 만든 뒤 포인트를 재계산한다.
지정한 범위 밖의 계정(user01 등) 데이터는 건드리지 않는다.
"""
import json
import random
import sys
from datetime import datetime, timedelta

import app as m
import game


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


FIRST, LAST = arg("--from", 2), arg("--to", 30)
CURRENT_BOOST = arg("--boost", 1.0)  # 이번 달(현재 시즌) 활동 배율
FOCUS = arg("--focus", 1.0)          # 도서관 가중치 지수 (1보다 크면 인기 도서관에 더 몰림)

random.seed(20261004 + FIRST)

USER_IDS = [f"user{n:02d}" for n in range(FIRST, LAST + 1)]

SURNAMES = "김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허남심노"
GIVEN = ["민준", "서연", "도윤", "하은", "시우", "지아", "하준", "서윤", "예준", "수아", "지호", "지유", "은우", "채원",
         "주원", "다은", "건우", "윤아", "현우", "소율", "지환", "예린", "태윤", "하린", "민재", "서아", "준서", "지민"]
NAMES = [random.choice(SURNAMES) + random.choice(GIVEN) for _ in USER_IDS]

# 카카오 책 검색으로 찾을 수 있는 ISBN (게시판·랭킹에 표지와 제목이 나온다)
BOOKS = {
    "9788936434120": "소년이 온다", "9788936434595": "채식주의자", "9788954682152": "작별하지 않는다",
    "9788954693462": "디 에센셜: 한강", "9791191114225": "작별인사", "9788954672214": "시선으로부터,",
    "9791190090018": "우리가 빛의 속도로 갈 수 없다면", "9791191824001": "지구 끝의 온실",
    "9791197377143": "어서 오세요, 휴남동 서점입니다", "9788936434267": "아몬드", "9788937473135": "82년생 김지영",
    "9791168340510": "파친코 1", "9788937460449": "데미안", "9788932917245": "어린 왕자", "9788934972464": "사피엔스",
    "9788934942467": "총 균 쇠", "9788983711540": "코스모스", "9791161571188": "불편한 편의점",
    "9791165341909": "달러구트 꿈 백화점", "9788901260716": "역행자", "9791193638859": "트렌드 코리아 2026",
    "9791168340770": "미움받을 용기", "9788983927620": "해리 포터와 마법사의 돌 1", "9788972756194": "나미야 잡화점의 기적",
    "9788954677158": "긴긴밤", "9791167740984": "도둑맞은 집중력", "9791189327156": "물고기는 존재하지 않는다",
    "9788932473901": "이기적 유전자", "9788937460616": "설국", "9788937462344": "참을 수 없는 존재의 가벼움",
}

HIGHLIGHTS = [
    "이 문장에서 한참을 멈춰 있었다.", "오늘의 나에게 꼭 필요한 이야기였다.", "읽는 내내 마음이 따뜻해졌다.",
    "다시 처음부터 읽고 싶어지는 장면.", "밑줄을 긋지 않을 수 없었다.", "생각할 거리가 많은 챕터였다.",
    "주인공의 선택이 오래 마음에 남는다.", "짧지만 강렬한 한 문단.", "친구에게 꼭 추천하고 싶은 부분.",
    "작가의 시선이 놀랍도록 섬세하다.", "도서관 창가에서 읽기 좋은 문장.", "결말을 알고 나니 앞부분이 다르게 읽힌다.",
    "익숙한 일상이 새롭게 보이기 시작했다.", "어려웠지만 끝까지 읽길 잘했다.", "책을 덮고 한동안 생각에 잠겼다.",
]
MEMOS = ["", "", "", "다음엔 같은 작가의 다른 책도 빌려 봐야겠다.", "독서 모임에서 이야기해 보고 싶다.",
         "한 번 더 읽으면 또 다르게 느껴질 것 같다.", "오늘은 집중이 잘 됐다."]

# 사용자가 많이 찾는 도서관일수록 가중치를 높게
LIBRARY_WEIGHTS = {"창원중앙도서관": 5, "상남도서관": 4, "성산도서관": 4, "국립창원대도서관": 3, "경남대표도서관": 3,
                   "명곡도서관": 2, "마산합포도서관": 2, "마산회원도서관": 2, "진해도서관": 2}

LEVELS = [("heavy", 0.6, 5), ("medium", 0.33, 10), ("light", 0.13, 14)]


def at_time(day, hour, minute):
    return datetime.combine(day, datetime.min.time()) + timedelta(hours=hour, minutes=minute)


def reset():
    users = m.User.query.filter(m.User.id.in_(USER_IDS)).all()
    for user in users:
        m.db.session.delete(user)  # 방문·기록·공감·주문·포인트는 외래키 CASCADE로 함께 삭제
    m.db.session.commit()
    print(f"기존 테스트 사용자 {len(users)}명 삭제")


def main():
    now = datetime.now()
    start = game.previous_season_start(game.previous_season_start(game.season_range(now.date())[0])).date()
    current_month = now.month
    libraries = m.Library.query.all()
    weights = [LIBRARY_WEIGHTS.get(lib.library_name, 1) ** FOCUS for lib in libraries]

    # 1) 사용자
    # 열심히:보통:가끔 = 5:10:14 비율을 인원수에 맞춰 배정
    plan = [level for level, p, count in LEVELS for _ in range(count)]
    plan = (plan * (len(USER_IDS) // len(plan) + 1))[:len(USER_IDS)]
    random.shuffle(plan)
    users = []
    for i, uid in enumerate(USER_IDS):
        user = m.User(username=NAMES[i], id=uid, password=uid, age=random.randint(18, 45), email=f"{uid}@example.com")
        m.db.session.add(user)
        level = plan[i]
        users.append({
            "user": user,
            "p": dict((lv, p) for lv, p, _ in LEVELS)[level],
            "home": random.choices(libraries, weights)[0],
            "second": random.choices(libraries, weights)[0] if random.random() < 0.5 else None,
            "popularity": random.uniform(0.3, 1.6),  # 공감을 많이 받는 정도
        })
    m.db.session.flush()

    # 2) 방문·독서 기록
    records = []
    counts = {"visits": 0, "records": 0, "likes": 0, "orders": 0}
    day = start
    month_mood = {}
    while day <= now.date():
        for u in users:
            mood = month_mood.setdefault((u["user"].user_id, day.month), random.uniform(0.4, 1.6))
            if day.month == current_month:
                mood *= CURRENT_BOOST
            if random.random() > u["p"] * mood:
                continue
            for n in range(2 if random.random() < 0.1 else 1):
                roll = random.random()
                library = u["home"] if roll < 0.65 else (u["second"] if roll < 0.85 and u["second"] else random.choice(libraries))
                visit_time = at_time(day, random.randint(7, 8), random.randint(0, 59)) if random.random() < 0.07 \
                    else at_time(day, random.randint(9, 19) + n, random.randint(0, 59))
                if visit_time > now:
                    continue
                m.db.session.add(m.LibraryVisit(user_id=u["user"].user_id, library_id=library.library_id,
                                                method=random.choice(["ocr", "ocr", "manual"]), visited_at=visit_time))
                counts["visits"] += 1
                for k in range(random.choices([0, 1, 2, 3], [2, 5, 3, 1])[0]):
                    record_time = visit_time + timedelta(minutes=random.randint(15, 150) + k * 20)
                    if random.random() < 0.06:
                        record_time = at_time(day, 22, random.randint(0, 59))
                    if record_time > now or record_time.date() != day or record_time < visit_time:
                        continue
                    record = m.UserRecord(user_id=u["user"].user_id, library_id=library.library_id,
                                          isbn=random.choice(list(BOOKS)), highlight=random.choice(HIGHLIGHTS),
                                          memo=random.choice(MEMOS), likes=0, visit_date=record_time)
                    m.db.session.add(record)
                    records.append((record, u))
                    counts["records"] += 1
        day += timedelta(days=1)
    m.db.session.flush()

    # 3) 공감: 인기 있는 사용자의 기록일수록 많이 받는다 (자기 기록 제외)
    for record, author in records:
        likers = [u for u in users if u is not author]
        n = min(len(likers), int(random.expovariate(1 / (1.6 * author["popularity"]))))
        for liker in random.sample(likers, n):
            like_time = record.visit_date + timedelta(minutes=random.randint(10, 60 * 72))
            if like_time > now:
                continue
            m.db.session.add(m.LikesRecord(user_id=liker["user"].user_id, record_id=record.record_id, created_at=like_time))
            record.likes += 1
            counts["likes"] += 1

    # 4) 도서배달 주문
    for u in users:
        if random.random() > 0.45:
            continue
        for _ in range(random.randint(1, 2)):
            order_time = datetime.combine(start, datetime.min.time()) + timedelta(
                seconds=random.randint(0, int((now - datetime.combine(start, datetime.min.time())).total_seconds())))
            order = m.Order(user_id=u["user"].user_id, address=f"창원시 {random.choice(['의창구', '성산구', '마산합포구', '진해구'])} 테스트로 {random.randint(1, 99)}",
                            created_at=order_time)
            m.db.session.add(order)
            m.db.session.flush()
            age_days = (now - order_time).days
            status = "반납완료" if age_days > 20 else "수거중" if age_days > 14 else "배송중"
            for isbn in random.sample(list(BOOKS), random.randint(1, 3)):
                m.db.session.add(m.OrderDetails(order_id=order.order_id, book_title=BOOKS[isbn], author="",
                                                library=random.choice(libraries).library_name,
                                                image_url="/static/imgfile/noimage.png", loan_status=status))
            counts["orders"] += 1
    m.db.session.commit()
    print("생성:", json.dumps(counts, ensure_ascii=False))

    # 5) 포인트·배지 재계산
    print("재계산:", m.rebuild_points())


if __name__ == "__main__":
    with m.app.app_context():
        exists = m.User.query.filter(m.User.id.in_(USER_IDS)).count()
        if "--reset" in sys.argv:
            reset()
        elif exists:
            sys.exit(f"테스트 사용자가 이미 {exists}명 있습니다. 다시 만들려면 --reset을 붙여 실행하세요.")
        main()
