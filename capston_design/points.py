"""포인트 계산: 활동마다 포인트·연속 활동 보너스·배지를 지급하고, 시즌 순위를 조회한다.
점수 숫자와 티어·배지 조건은 game.py에 있다."""
from datetime import date, datetime, timedelta

from sqlalchemy import desc, extract
from sqlalchemy.sql import func

import game
from models import db, User, Library, UserRecord, LikesRecord, LibraryVisit, PointEvent, UserBadge, Order


# ---------- 지급 ----------

def day_range(d):
    """그날 0시부터 다음 날 0시까지"""
    start = datetime.combine(d, datetime.min.time())
    return start, start + timedelta(days=1)


def total_points(user_id):
    return int(db.session.query(func.coalesce(func.sum(PointEvent.points), 0)).filter(PointEvent.user_id == user_id).scalar())


def active_dates(user_id, until):
    """도서관을 방문했거나 독서 기록을 남긴 날짜들"""
    visits = db.session.query(func.date(LibraryVisit.visited_at)).filter(
        LibraryVisit.user_id == user_id, LibraryVisit.visited_at <= until).distinct()
    records = db.session.query(func.date(UserRecord.visit_date)).filter(
        UserRecord.user_id == user_id, UserRecord.isbn != '', UserRecord.visit_date <= until).distinct()
    return {d for (d,) in visits} | {d for (d,) in records}


def badge_stats(user_id, until):
    """배지 조건 판단용 통계 (until 시점까지의 활동만)"""
    records = UserRecord.query.filter(UserRecord.user_id == user_id, UserRecord.isbn != '', UserRecord.visit_date <= until)
    visits = LibraryVisit.query.filter(LibraryVisit.user_id == user_id, LibraryVisit.visited_at <= until)
    return {
        "records": records.count(),
        "libraries": visits.with_entities(func.count(func.distinct(LibraryVisit.library_id))).scalar(),
        "streak": game.current_streak(active_dates(user_id, until), until.date()),
        "likes": LikesRecord.query.join(UserRecord, LikesRecord.record_id == UserRecord.record_id).filter(
            UserRecord.user_id == user_id, LikesRecord.created_at <= until).count(),
        "early_visits": visits.filter(extract("hour", LibraryVisit.visited_at) < 9).count(),
        "night_records": records.filter(extract("hour", UserRecord.visit_date) >= 22).count(),
        "orders": Order.query.filter(Order.user_id == user_id, Order.created_at <= until).count(),
    }


def apply_rules(user_id, kind, at, library_id=None, ref_id=None):
    """활동 하나(visit / record / like / order)에 포인트·연속 활동 보너스·배지를 지급한다.
    like는 공감을 받은 기록 작성자의 user_id로 호출한다. commit은 호출한 쪽에서 한다."""
    before = game.tier_for(total_points(user_id))
    rewards, notices, new_badges = [], [], []
    day_start, day_end = day_range(at.date())
    library = db.session.get(Library, library_id) if library_id else None

    def give(event_kind, points, label, event_library_id=library_id):
        db.session.add(PointEvent(user_id=user_id, library_id=event_library_id, kind=event_kind, points=points,
                                  label=label, ref_id=ref_id, created_at=at))
        db.session.flush()
        rewards.append({"label": label, "points": points})

    def has_event(event_kind, today_only=True, same_library=True):
        q = PointEvent.query.filter(PointEvent.user_id == user_id, PointEvent.kind == event_kind)
        if same_library:
            q = q.filter(PointEvent.library_id == library_id)
        if today_only:
            q = q.filter(PointEvent.created_at >= day_start, PointEvent.created_at < day_end)
        return q.first() is not None

    if kind == 'visit':
        if has_event('visit'):
            notices.append("오늘은 이미 이 도서관의 방문 포인트를 받았어요.")
        else:
            give('visit', game.VISIT_POINTS, f"{library.library_name} 방문")
        if not has_event('explore', today_only=False):
            give('explore', game.EXPLORE_POINTS, f"새 도서관 탐험: {library.library_name}")
    elif kind == 'record':
        today_records = PointEvent.query.filter(PointEvent.user_id == user_id, PointEvent.kind == 'record',
                                                PointEvent.created_at >= day_start, PointEvent.created_at < day_end).count()
        if today_records < game.RECORD_DAILY_LIMIT:
            give('record', game.RECORD_POINTS, "독서 기록")
        else:
            notices.append(f"독서 기록 포인트는 하루 {game.RECORD_DAILY_LIMIT}개까지 받을 수 있어요.")
    elif kind == 'like':
        give('like', game.LIKE_RECEIVED_POINTS, "받은 공감")

    # 연속 활동 보너스 (방문·기록만 활동으로 인정, 하루 한 번)
    if kind in ('visit', 'record'):
        streak = game.streak_length(active_dates(user_id, at), at.date())
        bonus = game.streak_bonus(streak)
        if bonus and not has_event('streak', same_library=False):
            give('streak', bonus, f"🔥 {streak}일 연속 활동", event_library_id=None)

    owned = {b.badge_code for b in UserBadge.query.filter_by(user_id=user_id)}
    for badge in game.badges_to_award(badge_stats(user_id, at), owned):
        db.session.add(UserBadge(user_id=user_id, badge_code=badge["code"], earned_at=at))
        give('badge', game.BADGE_POINTS, f"배지 획득: {badge['name']}", event_library_id=None)
        new_badges.append({"code": badge["code"], "name": badge["name"], "desc": badge["desc"]})

    points = total_points(user_id)
    after = game.tier_for(points)
    return {
        "rewards": rewards,
        "notices": notices,
        "new_badges": new_badges,
        "tier_up": after if after["rank"] > before["rank"] else None,
        "tier": after,
        "total_points": points,
    }


def rebuild_points():
    """모든 활동을 시간 순서대로 다시 돌려 포인트·배지를 처음부터 계산한다.
    점수 규칙을 바꾼 뒤 `flask --app app rebuild-points`로 실행한다."""
    # 예전 방식의 '방문 기록'(ISBN 없는 독서 기록)은 방문 테이블로 대체되었으므로 삭제
    removed = UserRecord.query.filter(UserRecord.isbn == '').delete()
    # 방문 기록이 없는 독서 기록은 그날 그 도서관에 방문한 것으로 채운다
    added = 0
    for record in UserRecord.query.all():
        start, _ = day_range(record.visit_date.date())
        visited = LibraryVisit.query.filter(
            LibraryVisit.user_id == record.user_id, LibraryVisit.library_id == record.library_id,
            LibraryVisit.visited_at >= start, LibraryVisit.visited_at <= record.visit_date).first()
        if not visited:
            db.session.add(LibraryVisit(user_id=record.user_id, library_id=record.library_id, method='backfill',
                                        visited_at=record.visit_date - timedelta(minutes=1)))
            added += 1
    PointEvent.query.delete()
    UserBadge.query.delete()
    db.session.commit()

    activities = [(v.visited_at, 0, v.visit_id, v.user_id, 'visit', v.library_id) for v in LibraryVisit.query.all()]
    activities += [(r.visit_date, 1, r.record_id, r.user_id, 'record', r.library_id) for r in UserRecord.query.all()]
    activities += [(like.created_at, 2, like.like_id, record.user_id, 'like', record.library_id)
                   for like, record in db.session.query(LikesRecord, UserRecord).join(
                       UserRecord, LikesRecord.record_id == UserRecord.record_id)]
    activities += [(o.created_at, 3, o.order_id, o.user_id, 'order', None) for o in Order.query.all()]
    activities.sort(key=lambda a: (a[0], a[1], a[2]))
    for at, _, ref_id, user_id, kind, library_id in activities:
        apply_rules(user_id, kind, at, library_id, ref_id)
    db.session.commit()
    return {"removed_old_visit_records": removed, "backfilled_visits": added, "activities": len(activities),
            "events": PointEvent.query.count(), "badges": UserBadge.query.count()}


# ---------- 시즌·순위 조회 ----------

def season_library_points(start=None, end=None):
    """{library_id: 포인트}. 기간(start~end)을 주면 그 시즌, 안 주면 지금까지 누적"""
    query = db.session.query(PointEvent.library_id, func.sum(PointEvent.points)).filter(
        PointEvent.library_id.isnot(None))
    if start:
        query = query.filter(PointEvent.created_at >= start, PointEvent.created_at < end)
    return {library_id: int(points) for library_id, points in query.group_by(PointEvent.library_id).all()}


def season_ranking(library_id, start=None, end=None):
    """[(user_id, 포인트)] 높은 순. 기간(start~end)을 주면 그 시즌, 안 주면 지금까지 누적"""
    total = func.sum(PointEvent.points)
    query = db.session.query(PointEvent.user_id, total).filter(PointEvent.library_id == library_id)
    if start:
        query = query.filter(PointEvent.created_at >= start, PointEvent.created_at < end)
    rows = query.group_by(PointEvent.user_id).order_by(desc(total), PointEvent.user_id).all()
    return [(user_id, int(points)) for user_id, points in rows]


def user_totals(user_ids):
    """{user_id: 누적 포인트}"""
    rows = db.session.query(PointEvent.user_id, func.sum(PointEvent.points)).filter(
        PointEvent.user_id.in_(user_ids)).group_by(PointEvent.user_id).all()
    return {user_id: int(points) for user_id, points in rows}


def past_champions(library_id, seasons=6):
    """이 도서관의 지난 시즌 1위 (최근 순)"""
    first_event = db.session.query(func.min(PointEvent.created_at)).filter(PointEvent.library_id == library_id).scalar()
    champions = []
    start, _ = game.season_range(date.today())
    for _ in range(seasons):
        start = game.previous_season_start(start)
        if not first_event or start < game.season_range(first_event)[0]:
            break
        ranking = season_ranking(library_id, start, game.season_range(start)[1])
        if ranking:
            user = db.session.get(User, ranking[0][0])
            champions.append({"season": game.season_label(start), "id": user.id, "user_id": user.user_id,
                              "points": ranking[0][1]})
    return champions


def profile_summary(user_id):
    """화면 상단 칩 등에 쓰는 요약 (티어·포인트·연속 활동)"""
    now = datetime.now()
    dates = active_dates(user_id, now)
    points = total_points(user_id)
    return {"total_points": points, "tier": game.tier_for(points),
            "streak": game.current_streak(dates, now.date()), "active_today": now.date() in dates}
