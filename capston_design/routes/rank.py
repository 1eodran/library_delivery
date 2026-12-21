"""순위·내 정보·지도 데이터"""
from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, redirect, render_template, request
from sqlalchemy import desc

import game
from books import get_book_info
from libraries import LIBRARY_POSITIONS
from models import db, User, Library, UserRecord, PointEvent, UserBadge
from points import (active_dates, badge_stats, past_champions, profile_summary, season_library_points,
                    season_ranking, user_totals)
from recap import recap_months

bp = Blueprint('rank', __name__)


@bp.route('/rank', methods=['GET'])
def rank_page():
    """도서관별 이번 시즌·전체 순위, 이 도서관의 서평, 명예의 전당"""
    library_name = request.args.get('library')
    library = Library.query.filter_by(library_name=library_name).first() if library_name else None
    if not library:
        return jsonify({"error": "해당 도서관이 존재하지 않습니다."}), 404

    today = date.today()
    start, end = game.season_range(today)
    library_points = season_library_points().get(library.library_id, 0)  # 도서관 레벨은 누적 포인트

    season = season_ranking(library.library_id, start, end)
    overall = season_ranking(library.library_id)
    users = {u.user_id: u for u in User.query.filter(User.user_id.in_([uid for uid, _ in overall]))}
    totals = user_totals(list(users))

    def to_rank_list(ranking):
        return [{"rank": i + 1, "user_id": uid, "id": users[uid].id, "points": points,
                 "tier": game.tier_for(totals.get(uid, 0))}
                for i, (uid, points) in enumerate(ranking)]
    rank_list = to_rank_list(season)
    overall_list = to_rank_list(overall)

    # 이 도서관에서 남긴 서평 (최근 순)
    records = UserRecord.query.filter(UserRecord.library_id == library.library_id, UserRecord.isbn != '') \
        .order_by(desc(UserRecord.visit_date)).all()
    writers = {u.user_id: u.id for u in User.query.filter(User.user_id.in_({r.user_id for r in records}))}
    reviews = []
    for record in records:
        book_info = get_book_info(record.isbn)
        if book_info:
            reviews.append({**record.to_dict(), **book_info, "id": writers.get(record.user_id)})

    # 로그인한 사용자의 순위 (gap: 한 단계 위와의 포인트 차이)
    me = None
    user_id = request.args.get('user_id', type=int)
    user = db.session.get(User, user_id) if user_id else None
    if user:
        mine = next((r for r in rank_list if r["user_id"] == user_id), None)
        mine_all = next((r for r in overall_list if r["user_id"] == user_id), None)
        me = {"id": user.id, "user_id": user_id, "of": len(rank_list),
              "overall_rank": mine_all["rank"] if mine_all else None,
              "overall_points": mine_all["points"] if mine_all else 0,
              "rank": mine["rank"] if mine else None,
              "points": mine["points"] if mine else 0,
              "gap": rank_list[mine["rank"] - 2]["points"] - mine["points"] if mine and mine["rank"] > 1 else None,
              **profile_summary(user_id)}

    return render_template(
        'rank.html',
        library_name=library.library_name,
        season_label=game.season_label(start),
        days_left=game.season_days_left(today),
        level=game.library_level(library_points),
        library_points=library_points,
        rank_list=rank_list,
        overall_list=overall_list,
        reviews=reviews,
        me=me,
        champions=past_champions(library.library_id),
    )


@bp.route('/profile')
def profile_page():
    """내 정보: 티어·연속 활동·활동 달력·시즌 순위·배지·포인트 내역"""
    user_id = request.args.get('user_id', type=int)
    user = db.session.get(User, user_id) if user_id else None
    if not user:
        return redirect('/login')

    now = datetime.now()
    today = now.date()
    start, end = game.season_range(today)

    stats = badge_stats(user_id, now)
    owned = {b.badge_code: b.earned_at for b in UserBadge.query.filter_by(user_id=user_id)}
    badges = game.badge_progress(stats, owned)

    history = db.session.query(PointEvent, Library.library_name) \
        .outerjoin(Library, PointEvent.library_id == Library.library_id) \
        .filter(PointEvent.user_id == user_id) \
        .order_by(desc(PointEvent.created_at), desc(PointEvent.event_id)).limit(30).all()

    # 이번 시즌 내가 포인트를 쌓은 도서관별 순위
    standings = []
    my_library_ids = db.session.query(PointEvent.library_id).filter(
        PointEvent.user_id == user_id, PointEvent.library_id.isnot(None),
        PointEvent.created_at >= start, PointEvent.created_at < end).distinct()
    for (library_id,) in my_library_ids:
        ranking = season_ranking(library_id, start, end)
        position = next(i for i, (uid, _) in enumerate(ranking) if uid == user_id)
        standings.append({"library_name": db.session.get(Library, library_id).library_name,
                          "rank": position + 1, "of": len(ranking), "points": ranking[position][1]})
    standings.sort(key=lambda s: (s["rank"], -s["points"]))

    # 최근 5주 활동 달력 (일요일 시작)
    dates = active_dates(user_id, now)
    first_day = today - timedelta(days=(today.weekday() + 1) % 7 + 28)
    calendar = [{"date": d, "active": d in dates, "future": d > today, "today": d == today}
                for d in (first_day + timedelta(days=i) for i in range(35))]

    return render_template(
        'profile.html',
        user=user,
        summary=profile_summary(user_id),
        stats=stats,
        badges=badges,
        earned_count=len(owned),
        history=history,
        standings=standings,
        season_label=game.season_label(start),
        days_left=game.season_days_left(today),
        calendar=calendar,
        recap_months=recap_months(user_id)[:6],
        game=game,
    )


@bp.route('/api/me')
def api_me():
    """화면 상단 칩용 요약 (티어·포인트·연속 활동)"""
    user_id = request.args.get('user_id', type=int)
    if not user_id or not db.session.get(User, user_id):
        return jsonify({"error": "로그인이 필요합니다."}), 401
    return jsonify(profile_summary(user_id))


@bp.route('/api/map', methods=['GET'])
def api_map():
    """홈 지도용: 도서관별 위치, 누적 포인트·레벨, 누적 1위"""
    points = season_library_points()
    libraries_by_name = {l.library_name: l for l in Library.query.all()}
    result = []
    for item in LIBRARY_POSITIONS:
        library = libraries_by_name.get(item["content"])
        if not library:
            continue
        library_points = points.get(library.library_id, 0)
        ranking = season_ranking(library.library_id)
        result.append({
            **item,
            "points": library_points,
            "level": game.library_level(library_points)["level"],
            "top_user": db.session.get(User, ranking[0][0]).id if ranking else None,
        })
    return jsonify(result)
