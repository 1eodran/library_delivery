"""포인트·티어·배지·시즌 규칙 (DB와 무관한 계산만 모아 둔 파일)

점수나 기준을 바꾸려면 이 파일의 상수만 고치면 된다.
바꾼 뒤 `flask --app app rebuild-points`를 실행하면 기존 활동에도 새 규칙이 적용된다.
"""
from datetime import date, datetime, timedelta

# ---------- 활동별 포인트 ----------
VISIT_POINTS = 50            # 도서관 방문 인증 (도서관별 하루 1회)
EXPLORE_POINTS = 100         # 처음 가 본 도서관 보너스
RECORD_POINTS = 30           # 독서 기록
RECORD_DAILY_LIMIT = 3       # 하루에 포인트를 받는 독서 기록 수
LIKE_RECEIVED_POINTS = 5     # 내 기록이 받은 공감 (공감을 누른 사람이 아니라 기록 작성자에게)
BADGE_POINTS = 50            # 배지 획득 보너스


def streak_bonus(days):
    """연속 활동 일수에 따른 보너스 (3일 +30, 7일 +100, 이후 7일마다 +100)"""
    if days == 3:
        return 30
    if days >= 7 and days % 7 == 0:
        return 100
    return 0


# ---------- 개인 티어 (누적 포인트) ----------
TIERS = [
    {"code": "bronze", "name": "브론즈", "min": 0},
    {"code": "silver", "name": "실버", "min": 300},
    {"code": "gold", "name": "골드", "min": 1000},
    {"code": "platinum", "name": "플래티넘", "min": 2500},
    {"code": "diamond", "name": "다이아", "min": 5000},
]


def tier_for(points):
    """누적 포인트로 티어와 다음 티어까지의 진행률 계산"""
    index = max(i for i, t in enumerate(TIERS) if points >= t["min"])
    tier = TIERS[index]
    nxt = TIERS[index + 1] if index + 1 < len(TIERS) else None
    if nxt:
        progress = int((points - tier["min"]) / (nxt["min"] - tier["min"]) * 100)
        to_next = nxt["min"] - points
    else:
        progress, to_next = 100, 0
    return {**tier, "rank": index, "next": nxt, "progress": progress, "to_next": to_next}


# ---------- 도서관 레벨 (누적 포인트) ----------
# Lv1 ~ Lv10 시작 포인트. 도서관 레벨이 흔해지면 목록 끝에 숫자를 더하면 레벨이 늘어난다
# (아이콘은 static/js/game.js의 MAX_BUILDING_LEVEL·LEVEL_COLORS도 같이 늘린다)
LIBRARY_LEVELS = [0, 1000, 2500, 5000, 8000, 12000, 17000, 23000, 30000, 40000]


def library_level(points):
    level = max(i for i, m in enumerate(LIBRARY_LEVELS) if points >= m) + 1
    current_min = LIBRARY_LEVELS[level - 1]
    next_min = LIBRARY_LEVELS[level] if level < len(LIBRARY_LEVELS) else None
    progress = int((points - current_min) / (next_min - current_min) * 100) if next_min else 100
    return {"level": level, "min": current_min, "next_min": next_min, "progress": progress}


# ---------- 배지 ----------
# stat: 아래 badge_stats()가 계산하는 값의 이름, goal: 달성 기준
BADGES = [
    {"code": "first_record", "name": "첫 기록", "desc": "독서 기록 1개 작성", "stat": "records", "goal": 1},
    {"code": "reader_10", "name": "열 권의 독서가", "desc": "독서 기록 10개 작성", "stat": "records", "goal": 10},
    {"code": "reader_30", "name": "책벌레", "desc": "독서 기록 30개 작성", "stat": "records", "goal": 30},
    {"code": "reader_50", "name": "독서왕", "desc": "독서 기록 50개 작성", "stat": "records", "goal": 50},
    {"code": "explorer_3", "name": "도서관 탐험가", "desc": "서로 다른 도서관 3곳 방문", "stat": "libraries", "goal": 3},
    {"code": "explorer_7", "name": "도서관 여행자", "desc": "서로 다른 도서관 7곳 방문", "stat": "libraries", "goal": 7},
    {"code": "explorer_all", "name": "창원 정복", "desc": "창원시 도서관 15곳 모두 방문", "stat": "libraries", "goal": 15},
    {"code": "streak_3", "name": "작심삼일 극복", "desc": "3일 연속 활동", "stat": "streak", "goal": 3},
    {"code": "streak_7", "name": "일주일 개근", "desc": "7일 연속 활동", "stat": "streak", "goal": 7},
    {"code": "streak_30", "name": "한 달 개근", "desc": "30일 연속 활동", "stat": "streak", "goal": 30},
    {"code": "liked_10", "name": "공감 받는 기록", "desc": "공감 10개 받기", "stat": "likes", "goal": 10},
    {"code": "liked_50", "name": "인기 독서가", "desc": "공감 50개 받기", "stat": "likes", "goal": 50},
    {"code": "early_bird", "name": "아침형 독서가", "desc": "오전 9시 전에 도서관 방문", "stat": "early_visits", "goal": 1},
    {"code": "night_owl", "name": "올빼미 독서가", "desc": "밤 10시 이후 독서 기록", "stat": "night_records", "goal": 1},
    {"code": "first_delivery", "name": "첫 책 배달", "desc": "도서배달 첫 주문", "stat": "orders", "goal": 1},
]
BADGES_BY_CODE = {b["code"]: b for b in BADGES}


def badges_to_award(stats, owned_codes):
    return [b for b in BADGES if b["code"] not in owned_codes and stats.get(b["stat"], 0) >= b["goal"]]


def badge_progress(stats, owned):
    """배지별 진행 상황 (owned: {code: earned_at})"""
    return [
        {**b, "earned": b["code"] in owned, "earned_at": owned.get(b["code"]),
         "current": min(stats.get(b["stat"], 0), b["goal"])}
        for b in BADGES
    ]


# ---------- 연속 활동 ----------
def streak_length(active_dates, on):
    """on 날짜까지 끊기지 않고 이어진 활동 일수 (on에 활동이 없으면 0)"""
    days = 0
    d = on
    while d in active_dates:
        days += 1
        d -= timedelta(days=1)
    return days


def current_streak(active_dates, today):
    """오늘 아직 활동하지 않았어도 어제까지 이어졌다면 유지 중인 것으로 본다"""
    if today in active_dates:
        return streak_length(active_dates, today)
    return streak_length(active_dates, today - timedelta(days=1))


# ---------- 월간 시즌 ----------
def season_range(d):
    """d가 속한 달의 [시작, 다음 달 시작)"""
    start = datetime(d.year, d.month, 1)
    end = datetime(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return start, end


def previous_season_start(start):
    return season_range(start - timedelta(days=1))[0]


def season_label(start):
    return f"{start.year}년 {start.month}월 시즌"


def season_days_left(today):
    """today(date)부터 시즌 종료까지 남은 일수"""
    _, end = season_range(today)
    return (end.date() - today).days
