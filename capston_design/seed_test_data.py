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

from werkzeug.security import generate_password_hash

import models as m
from app import app
from points import rebuild_points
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

# 책별 실제 문구 (인상 깊은 문구 칸에 들어간다)
# ISBN은 카카오 책 검색으로 표지가 나오는 판본. 문구는 널리 인용되는 번역 문장이라 판본마다 표현이 조금 다를 수 있다.
QUOTES = {
    "9788937460449": ("데미안", [
        "새는 알에서 나오려고 투쟁한다. 알은 세계이다. 태어나려는 자는 하나의 세계를 깨뜨려야 한다.",
        "새는 신에게로 날아간다. 신의 이름은 아브락사스.",
        "나는 내 속에서 솟아 나오려는 것, 바로 그것을 살아 보려 했다. 왜 그것이 그토록 어려웠을까?",
        "우리가 어떤 사람을 미워한다면, 그건 그의 모습 속에 있는 우리 자신의 무언가를 미워하는 것이다.",
    ]),
    "9788932917245": ("어린 왕자", [
        "가장 중요한 것은 눈에 보이지 않아.",
        "네가 오후 네 시에 온다면, 나는 세 시부터 행복해지기 시작할 거야.",
        "사막이 아름다운 건 어딘가에 샘을 감추고 있기 때문이야.",
        "네 장미꽃을 그렇게 소중하게 만든 건 네가 장미꽃에게 쏟은 시간이야.",
        "어른들은 누구나 처음엔 어린이였다. 그러나 그것을 기억하는 어른은 별로 없다.",
        "내 비밀은 이거야. 아주 간단해. 오로지 마음으로 보아야 잘 보인다는 것.",
    ]),
    "9788937460753": ("위대한 개츠비", [
        "그러므로 우리는 물결을 거스르는 배처럼, 쉴 새 없이 과거 속으로 밀려나면서도 끝내 앞으로 나아가는 것이다.",
        "개츠비는 그 초록색 불빛을 믿었다. 해가 갈수록 우리에게서 멀어지기만 하는 황홀한 미래를.",
        "누군가를 비판하고 싶을 때면, 세상 사람들이 다 너처럼 유리한 처지에 있지는 않다는 걸 기억해라.",
    ]),
    "9788937460470": ("호밀밭의 파수꾼", [
        "말하자면 호밀밭의 파수꾼이 되고 싶은 거지.",
        "내가 할 일은 아이들이 절벽으로 떨어질 것 같으면 재빨리 붙잡아 주는 거야.",
        "누구에게든 아무 말도 하지 마. 말을 하게 되면, 모든 사람이 그리워지기 시작하니까.",
    ]),
    "9788937443848": ("이방인", [
        "오늘 엄마가 죽었다. 아니, 어쩌면 어제.",
        "그것은 어머니의 장례식을 치르던 그날과 똑같은 태양이었다.",
        "나는 처음으로 세계의 다정한 무관심에 마음을 열었다.",
    ]),
    "9788937462788": ("노인과 바다", [
        "인간은 패배하도록 만들어지지 않았다. 인간은 파괴될 수는 있어도 패배하지는 않는다.",
        "희망을 버리는 것처럼 어리석은 일은 없어.",
        "매일은 새로운 날이다. 운이 따르는 것이 더 좋겠지만, 나는 정확하고 싶다.",
        "물속의 고기 놈에게도 먹이를 줄 수 있으면 좋을 텐데. 저놈은 나와 형제간이니까.",
    ]),
    "9788937460777": ("1984", [
        "빅 브라더가 당신을 지켜보고 있다.",
        "전쟁은 평화. 자유는 예속. 무지는 힘.",
        "과거를 지배하는 자가 미래를 지배하고, 현재를 지배하는 자가 과거를 지배한다.",
        "4월의 맑고 쌀쌀한 날이었다. 시계가 13시를 알리고 있었다.",
        "자유란 2 더하기 2는 4라고 말할 수 있는 자유다.",
    ]),
    "9788937460050": ("동물농장", [
        "모든 동물은 평등하다. 그러나 어떤 동물은 다른 동물보다 더 평등하다.",
        "네 다리는 좋고, 두 다리는 나쁘다.",
        "답은 딱 한 마디, 인간이오. 인간이야말로 우리에게 유일한 진짜 적이오.",
        "힘이 약하든 강하든, 머리가 영리하든 우둔하든 우리는 모두 형제입니다.",
        "마치 온 세상이 거꾸로 선 것 같았다.",
    ]),
    "9788937462191": ("안나 카레니나", [
        "행복한 가정은 모두 비슷하지만, 불행한 가정은 저마다의 이유로 불행하다.",
        "그는 사랑이 그를 절망으로부터 구해 주는 것을 느꼈다.",
    ]),
    "9788937460043": ("변신", [
        "어느 날 아침, 그레고르 잠자는 불안한 꿈에서 깨어나자 자신이 침대 속에서 한 마리의 흉측한 벌레로 변해 있는 것을 발견했다.",
    ]),
    "9788937460883": ("오만과 편견", [
        "재산깨나 있는 독신 남자에게 아내가 꼭 필요하다는 것은 누구나 인정하는 진리이다.",
        "제 감정을 억제할 수가 없습니다. 제가 당신을 얼마나 깊이 사모하고 사랑하는지 말입니다.",
        "그 사람하고는 절대, 영원히 춤추지 않겠다고 장담할 수 있어요.",
    ]),
    "9788937460586": ("싯다르타", [
        "지식은 전달할 수 있지만 지혜는 전달할 수가 없네.",
        "그는 강물에게서 쉬지 않고 배웠다. 무엇보다도 그는 강물에게서 귀 기울여 듣는 법을 배웠다.",
        "세상과 나를 미워하지 않고, 사랑과 존경심으로 바라보는 데에만 관심이 있을 뿐이지.",
    ]),
    "9788937460036": ("햄릿", [
        "사느냐 죽느냐, 그것이 문제로다.",
        "약한 자여, 그대 이름은 여자니라.",
        "덴마크라는 나라에서 무언가 썩어 가고 있다.",
    ]),
    "9788937461033": ("인간 실격", [
        "부끄럼 많은 생애를 보냈습니다.",
        "저는 인간의 삶이라는 것을 도무지 이해할 수 없습니다.",
        "인간은 서로를 전혀 모릅니다.",
    ]),
    "9788937437564": ("참을 수 없는 존재의 가벼움", [
        "한 번은 중요하지 않다. 한 번뿐인 것은 전혀 없었던 것과 같다.",
        "그렇다면 무엇을 택할까? 무거움 아니면 가벼움?",
        "정조가 우리 삶에 통일성을 부여하며, 정조가 없다면 우리 삶은 수천 조각의 덧없는 인상으로 흩어져 버릴 것이다.",
    ]),
    "9788932909349": ("그리스인 조르바", [
        "말하자면 나 자신을 해방해 비로소 진정한 인간이 된 겁니다.",
        "나는 내가 먹는 걸 가지고 일과 즐거움을 만들어 냅니다.",
        "펄떡펄떡 뛰는 심장과 푸짐한 말을 쏟아 내는 커다란 입과 위대한 야성의 정신을 가진 사람.",
    ]),
    "9788937460340": ("백년의 고독", [
        "많은 세월이 흐른 뒤, 총살형 집행대 앞에 선 아우렐리아노 부엔디아 대령은 아버지를 따라 얼음 구경을 갔던 먼 옛날 오후를 떠올렸다.",
    ]),
    "9788937460432": ("고도를 기다리며", [
        "우리는 고도, 그 자에게 묶여 있어!",
        "디디, 우린 늘 이렇게 뭔가를 찾아내는 거야. 그래서 살아 있다는 걸 실감하게 되는구나.",
        "아무 일도 일어나지 않아. 아무도 오지 않고, 아무도 가지 않아. 끔찍해.",
    ]),
    "9788937463105": ("노르웨이의 숲", [
        "죽음은 삶의 반대편에 있는 것이 아니라, 삶의 일부로 존재한다.",
        "나와 기즈키가 열여섯, 일곱 살에 공유한 것의 어떤 부분은 벌써 사라져 버렸으며, 그것은 아무리 한탄한들 다시는 돌아오지 못한다.",
    ]),
    "9788937460616": ("설국", [
        "국경의 긴 터널을 빠져나오자 설국이었다.",
        "밤의 밑바닥이 하얘졌다. 신호소에 기차가 멈춰 섰다.",
    ]),
    "9788936434120": ("소년이 온다", [
        "네가 죽은 뒤 장례식을 치르지 못해, 내 삶이 장례식이 되었다.",
        "봄에 피는 꽃들 속에, 눈송이들 속에, 날마다 찾아오는 저녁들 속에.",
        "이상하다, 살아 있는 것과 닿았던 감각은. 불에 데었던 것도, 상처를 입은 것도 아닌데 살갗에서 지워지지 않는다.",
    ]),
    "9788936434595": ("채식주의자", [
        "아내가 채식을 시작하기 전까지, 나는 그녀가 특별한 데라고는 없는 여자라고 생각했다.",
        "너무 많은 고기를 먹었어. 그 목숨들이 고스란히 그 자리에 걸려 있는 거야.",
        "순간 한 번도 들어가 본 적이 없는 그녀의 머릿속이, 그 내부가 까마득히 깊은 함정처럼 느껴졌다.",
    ]),
    "9788996991342": ("미움받을 용기", [
        "자유란 타인에게 미움을 받는 것이다.",
        "인간의 고민은 전부 인간관계에서 비롯된 고민이다.",
    ]),
    "9788983711892": ("코스모스", [
        "코스모스는 과거에도 있었고 현재에도 있으며 미래에도 있을 그 모든 것이다.",
    ]),
    "9788932473901": ("이기적 유전자", [
        "우리는 생존 기계다. 즉 유전자로 알려진 이기적인 분자를 보존하기 위해 맹목적으로 프로그램된 로봇 운반자다.",
    ]),
    "9791168340510": ("파친코", [
        "역사가 우리를 망쳐 놨지만 그래도 상관없다.",
    ]),
}
BOOKS = {isbn: title for isbn, (title, _) in QUOTES.items()}
QUOTE_LIST = [(isbn, quote) for isbn, (_, quotes) in QUOTES.items() for quote in quotes]

# 메모 칸에 들어가는 짧은 감상
MEMOS = ["", "", "", "다음엔 같은 작가의 다른 책도 빌려 봐야겠다.", "독서 모임에서 이야기해 보고 싶다.",
         "한 번 더 읽으면 또 다르게 느껴질 것 같다.", "오늘은 집중이 잘 됐다.",
         "이 문장에서 한참을 멈춰 있었다.", "오늘의 나에게 꼭 필요한 이야기였다.", "읽는 내내 마음이 따뜻해졌다.",
         "다시 처음부터 읽고 싶어지는 장면.", "밑줄을 긋지 않을 수 없었다.", "생각할 거리가 많은 챕터였다.",
         "주인공의 선택이 오래 마음에 남는다.", "친구에게 꼭 추천하고 싶은 부분.", "작가의 시선이 놀랍도록 섬세하다.",
         "결말을 알고 나니 앞부분이 다르게 읽힌다.", "익숙한 일상이 새롭게 보이기 시작했다.",
         "어려웠지만 끝까지 읽길 잘했다.", "책을 덮고 한동안 생각에 잠겼다."]


def pick_quote(used):
    """이 사용자가 아직 쓰지 않은 (ISBN, 문구)를 고른다. 다 썼으면 처음부터 다시."""
    left = [q for q in QUOTE_LIST if q not in used] or QUOTE_LIST
    choice = random.choice(left)
    used.add(choice)
    return choice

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
        user = m.User(username=NAMES[i], id=uid, password=generate_password_hash(uid), age=random.randint(18, 45), email=f"{uid}@example.com")
        m.db.session.add(user)
        level = plan[i]
        users.append({
            "user": user,
            "p": dict((lv, p) for lv, p, _ in LEVELS)[level],
            "home": random.choices(libraries, weights)[0],
            "second": random.choices(libraries, weights)[0] if random.random() < 0.5 else None,
            "popularity": random.uniform(0.3, 1.6),  # 공감을 많이 받는 정도
            "quotes": set(),  # 이미 쓴 문구 (한 사람이 같은 문구를 두 번 쓰지 않게)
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
                    isbn, quote = pick_quote(u["quotes"])
                    record = m.UserRecord(user_id=u["user"].user_id, library_id=library.library_id,
                                          isbn=isbn, highlight=quote,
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
    print("재계산:", rebuild_points())


if __name__ == "__main__":
    with app.app_context():
        exists = m.User.query.filter(m.User.id.in_(USER_IDS)).count()
        if "--reset" in sys.argv:
            reset()
        elif exists:
            sys.exit(f"테스트 사용자가 이미 {exists}명 있습니다. 다시 만들려면 --reset을 붙여 실행하세요.")
        main()
