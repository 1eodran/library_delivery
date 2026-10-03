"""독서 기록: 책 찾기(바코드·ISBN) → 기록 쓰기 → 목록·상세·수정·삭제, 공감"""
import base64
from datetime import datetime

import cv2
import numpy as np
from flask import Blueprint, jsonify, redirect, render_template, request

import game
from books import get_book_info
from models import db, User, Library, UserRecord, LikesRecord
from points import apply_rules, profile_summary
from scan import extract_isbn_from_image

bp = Blueprint('records', __name__)


# ---------- 책 찾기 ----------

@bp.route('/scan-barcode', methods=['POST'])
def scan_barcode():
    """카메라로 찍은 바코드 사진(Base64)에서 ISBN을 읽고 책 정보를 돌려준다."""
    data = request.get_json()
    image_data = data.get('image')
    if not image_data:
        return jsonify({"error": "이미지가 제공되지 않았습니다."}), 400

    image_data = image_data.split(",")[1]
    npimg = np.frombuffer(base64.b64decode(image_data), np.uint8)
    img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    # 인식이 안 될 때 확인할 수 있도록 마지막으로 찍은 사진을 남긴다
    capture_path = "captured_barcode_image.jpg"
    cv2.imwrite(capture_path, img)
    print(f"이미지 저장 완료: {capture_path}")

    isbn = extract_isbn_from_image(img)
    print("인식된 ISBN:", isbn)
    if isbn:
        book_info = get_book_info(isbn)
        print("카카오 API 응답:", book_info)
        if book_info:
            rendered_html = render_template('bookInfo.html', book_info=book_info)
            return jsonify({"book_info": book_info, "html": rendered_html})
        else:
            return jsonify({"error": "책 정보를 찾을 수 없습니다."}), 404
    else:
        return jsonify({"error": "ISBN을 인식하지 못했습니다."}), 400


@bp.route('/submit-isbn', methods=['POST'])
def submit_isbn():
    """ISBN 직접 입력. 책을 못 찾으면 책 정보를 직접 입력하는 화면으로."""
    isbn = request.form.get("isbn")
    if not isbn:
        return render_template("insertisbn.html", error="ISBN을 입력해주세요.")

    book_info = get_book_info(isbn)
    if book_info:
        return render_template("bookInfo.html", book_info=book_info)
    else:
        return render_template("insertbookinfo.html", error="책 정보를 찾을 수 없습니다.\n도서 정보를 입력해주세요.")


# ---------- 기록 쓰기 ----------

@bp.route('/submit-bookinfo', methods=['POST'])
def submit_bookinfo():
    """직접 입력한 책 정보로 기록 쓰기 화면을 연다."""
    isbn = request.form.get('isbn')
    title = request.form.get('title')
    author = request.form.get('author')
    publisher = request.form.get('publisher')

    print(f"ISBN: {isbn}")
    print(f"Title: {title}")
    print(f"Author: {author}")
    print(f"Publisher: {publisher}")

    return render_template('contentwrite.html', isbn=isbn, title=title, author=author, publisher=publisher)


@bp.route('/contentwrite', methods=['POST'])
def contentwrite():
    """찾은 책 정보(표지 포함)로 기록 쓰기 화면을 연다."""
    title = request.form.get('title')
    author = request.form.get('author')
    publisher = request.form.get('publisher')
    image = request.form.get('image')
    link = request.form.get('link')
    isbn = request.form.get('isbn')

    return render_template('contentwrite.html', title=title, author=author, publisher=publisher, image=image, link=link, isbn=isbn)


@bp.route('/user_records', methods=['POST'])
def add_user_record():
    """독서 기록 저장 + 포인트 지급. 도서관 인증(library_id)이 있어야 한다."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "요청 데이터가 비어 있습니다."}), 400
    print(data)

    user_id = data.get('user_id')
    library_id = data.get('library_id')
    isbn = data.get('isbn')
    highlight = data.get('highlight', '')
    memo = data.get('memo', '')

    if not db.session.get(Library, library_id):
        return jsonify({"error": "도서관 인증을 먼저 해주세요."}), 400

    try:
        now = datetime.now()
        new_record = UserRecord(
            user_id=user_id,
            library_id=library_id,
            isbn=isbn,
            highlight=highlight,
            memo=memo,
            visit_date=now
        )
        db.session.add(new_record)
        db.session.flush()
        result = apply_rules(user_id, 'record', now, library_id, new_record.record_id)
        db.session.commit()

        return jsonify({
            "message": "독서 기록이 성공적으로 추가되었습니다.",
            "record_id": new_record.record_id,
            **result
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"Error occurred: {e}")
        return jsonify({"error": "독서 기록 추가에 실패했습니다."}), 500


# ---------- 목록·상세·수정·삭제 ----------

@bp.route('/board')
def board():
    """한 사용자의 독서 기록 목록"""
    user_id = request.args.get('user_id')
    if not user_id or not user_id.isdigit():
        return redirect('/login')

    records = UserRecord.query.filter_by(user_id=user_id).all()
    records_data = [record.to_dict() for record in records]

    # 기록마다 ISBN으로 책 정보(제목·표지)를 붙인다. 책을 못 찾은 기록은 뺀다.
    records_bookinfos_data = []
    for record in records_data:
        isbn = record.get("isbn")

        if isbn:
            book_info = get_book_info(isbn)
            if book_info:
                record_with_info = {**record, **book_info}
                records_bookinfos_data.append(record_with_info)

    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return redirect('/')

    return render_template('board.html', records_bookinfos_data=records_bookinfos_data, id=user.id,
                           owner_id=user.user_id, summary=profile_summary(user.user_id))


@bp.route('/boardcontent10', methods=['GET'])
@bp.route('/boardcontent11', methods=['GET'])
def board_content():
    """독서 기록 상세 (내 기록·다른 사람 기록 모두). 수정·삭제 버튼은 작성자에게만 보인다."""
    record_id = request.args.get('record_id')
    if not record_id:
        return jsonify({"error": "record_id가 제공되지 않았습니다."}), 400

    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "해당 record_id에 대한 데이터를 찾을 수 없습니다."}), 404

    book_info = get_book_info(record.isbn)
    if not book_info:
        return jsonify({"error": "해당 ISBN에 대한 책 정보를 찾을 수 없습니다."}), 404

    record_with_info = {**record.to_dict(), **book_info}
    writer = db.session.get(User, record.user_id)
    library = db.session.get(Library, record.library_id)
    return render_template('record_detail.html', record=record_with_info,
                           writer=writer.id if writer else None,
                           library_name=library.library_name if library else None)


@bp.route('/boardupdate10')
def board_update():
    """기록 수정 화면"""
    record_id = request.args.get('record_id')

    if not record_id:
        return jsonify({"error": "record_id가 제공되지 않았습니다."}), 400

    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "해당 record_id에 대한 데이터를 찾을 수 없습니다."}), 404

    book_info = get_book_info(record.isbn)
    if not book_info:
        return jsonify({"error": "해당 ISBN에 대한 책 정보를 찾을 수 없습니다."}), 404

    record_with_info = {
        **record.to_dict(),
        **book_info
    }

    return render_template('boardupdate10.html', record=record_with_info)


@bp.route('/update_record/<int:record_id>', methods=['POST'])
def update_record(record_id):
    """인상 깊은 문구·메모 수정 저장"""
    data = request.get_json()
    highlight = data.get('highlight')
    memo = data.get('memo')

    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "Record not found"}), 404

    record.highlight = highlight
    record.memo = memo
    db.session.commit()

    return jsonify({"message": "Record updated successfully"}), 200


@bp.route('/delete_record/<int:record_id>', methods=['DELETE'])
def delete_record(record_id):
    record = UserRecord.query.filter_by(record_id=record_id).first()
    if not record:
        return jsonify({"error": "Record not found"}), 404

    try:
        db.session.delete(record)
        db.session.commit()
        return jsonify({"message": "Record deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ---------- 공감 ----------

@bp.route('/update_likes', methods=['POST'])
def update_likes():
    """공감(좋아요). 포인트는 공감을 받은 기록 작성자에게 간다. 내 기록·중복 공감은 막는다."""
    data = request.get_json() or {}
    record_id = data.get('record_id')
    user_id = data.get('user_id')

    if not record_id or not str(user_id).isdigit():
        return jsonify({"error": "로그인이 필요합니다."}), 400

    record = db.session.get(UserRecord, record_id)
    if not record:
        return jsonify({"error": "해당 기록을 찾을 수 없습니다."}), 404
    if record.user_id == int(user_id):
        return jsonify({"error": "내 기록에는 공감할 수 없어요."}), 400
    if LikesRecord.query.filter_by(user_id=user_id, record_id=record_id).first():
        return jsonify({"error": "이미 공감한 기록입니다."}), 400

    try:
        now = datetime.now()
        record.likes = (record.likes or 0) + 1
        like = LikesRecord(user_id=user_id, record_id=record_id, created_at=now)
        db.session.add(like)
        db.session.flush()
        apply_rules(record.user_id, 'like', now, record.library_id, like.like_id)
        db.session.commit()
        return jsonify({"message": f"공감했어요! 작성자에게 +{game.LIKE_RECEIVED_POINTS}P", "likes": record.likes}), 200
    except Exception as e:
        db.session.rollback()
        print(f"공감 처리 중 오류: {e}")
        return jsonify({"error": "공감 처리 중 오류가 발생했습니다."}), 500
