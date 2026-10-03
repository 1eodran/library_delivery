"""도서 배달: 창원시 도서관 소장 도서 검색, 주문, 주문 내역, 반납 신청"""
import json
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from flask import Blueprint, jsonify, render_template, request

from models import db, Order, OrderDetails
from points import apply_rules

bp = Blueprint('delivery', __name__)

MAX_ORDER_BOOKS = 5  # 한 번에 신청 가능한 최대 권수 (searchlibchangwon.html의 MAX_BOOKS와 같게)


@bp.route('/searchlibchangwon', methods=['GET', 'POST'])
def searchlibchangwon():
    """POST: 창원시 도서관사업소 통합검색 결과 페이지를 받아 책 목록을 뽑는다."""
    if request.method == 'POST':
        search_query = request.form.get('search_query')
        selected_library = request.form.get('selected_library')  # 도서관 코드 (예: MA)

        print(f"검색어: {search_query}, 선택한 도서관: {selected_library}")

        if not search_query or not selected_library:
            return render_template('searchlibchangwon.html', error="검색어와 도서관을 모두 입력해주세요.")

        try:
            response = requests.get(
                "https://searchlib.changwon.go.kr/index.php",
                params={
                    "mod": "wdDataSearch",
                    "act": "searchIList",
                    "item": "total",
                    "word": search_query,
                    f"manageCode[{selected_library}]": selected_library,
                },
                timeout=20,
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            books = []
            for book_div in soup.select('.list'):
                try:
                    title = book_div.select_one('.ico-bk a').get_text(strip=True)
                    author = book_div.select_one('li strong:contains("저자") + span').get_text(strip=True)
                    library = book_div.select_one('.blue').get_text(strip=True)
                    status = book_div.select_one('.using1, .using2, .nonone').get_text(strip=True)  # 대출가능 / 대출중 등
                    img_tag = book_div.select_one('img')
                    img_url = img_tag['src'] if img_tag else '이미지 없음'
                    books.append({
                        "title": title,
                        "author": author,
                        "library": library,
                        "status": status,
                        "image_url": img_url
                    })
                except AttributeError as e:
                    print(f"검색 결과 추출 중 오류 발생: {e}")
                    continue

            return render_template('searchlibchangwon.html', books=books, search_query=search_query)

        except Exception as e:
            print(f"도서관 검색 중 오류: {e}")
            return render_template('searchlibchangwon.html', error="검색 중 오류가 발생했습니다.")

    return render_template('searchlibchangwon.html')


@bp.route('/submit_order', methods=['POST'])
def submit_order():
    """대출 신청(주문) 저장. selected_books는 책 정보 JSON 문자열의 목록이다."""
    data = request.get_json()

    if not data or 'selected_books' not in data or 'address' not in data or 'user_id' not in data:
        return jsonify({"error": "유효한 데이터가 아닙니다.", "received_data": data}), 400

    selected_books = data['selected_books']
    address = data['address']
    user_id = data['user_id']

    if len(selected_books) > MAX_ORDER_BOOKS:
        return jsonify({"error": f"한 번에 최대 {MAX_ORDER_BOOKS}권까지 신청할 수 있습니다."}), 400

    try:
        new_order = Order(user_id=user_id, address=address, created_at=datetime.now())
        db.session.add(new_order)
        db.session.flush()  # 주문 ID 생성 (책 저장 실패 시 주문도 함께 취소되도록 commit은 마지막에)

        for book in selected_books:
            book_data = json.loads(book)
            new_order_detail = OrderDetails(
                order_id=new_order.order_id,
                book_title=book_data['title'],
                author=book_data.get('author', 'N/A'),
                library=book_data.get('library', 'N/A'),
                image_url=book_data.get('image_url', '')
            )
            db.session.add(new_order_detail)

        result = apply_rules(int(user_id), 'order', new_order.created_at, ref_id=new_order.order_id)  # 첫 배달 배지
        db.session.commit()
        return jsonify({"message": "주문이 완료되었습니다.", "order_id": new_order.order_id, **result}), 201

    except Exception as e:
        db.session.rollback()
        print(f"Error saving order: {e}")
        return jsonify({"error": "주문 저장 중 오류가 발생했습니다."}), 500


@bp.route('/get_orders', methods=['GET'])
def get_orders():
    """한 사용자의 주문 목록 (주문마다 담긴 책 포함)"""
    user_id = request.args.get('user_id')

    if not user_id:
        return jsonify({"error": "로그인이 필요합니다."}), 400

    try:
        orders = Order.query.filter_by(user_id=user_id).all()
        result = []

        for order in orders:
            order_details = OrderDetails.query.filter_by(order_id=order.order_id).all()
            books = [
                {
                    "order_details_id": detail.order_details_id,
                    "title": detail.book_title,
                    "author": detail.author,
                    "library": detail.library,
                    "image_url": detail.image_url,
                    "loan_status": detail.loan_status
                }
                for detail in order_details
            ]

            result.append({
                "order_id": order.order_id,
                "user_id": order.user_id,
                "address": order.address,
                "created_at": order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                "books": books,
            })

        return jsonify({"orders": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/return_request', methods=['POST'])
def return_request():
    """반납 신청: 책의 대출 상태를 '수거중'으로 바꾼다."""
    data = request.get_json()
    order_details_id = data.get('order_details_id')

    if not order_details_id:
        return jsonify({"error": "order_details_id가 필요합니다."}), 400

    try:
        order_details_id = int(order_details_id)
    except ValueError:
        return jsonify({"error": "유효한 order_details_id가 아닙니다."}), 400

    order_detail = OrderDetails.query.filter_by(order_details_id=order_details_id).first()
    if not order_detail:
        return jsonify({"error": "해당 주문 상세 정보를 찾을 수 없습니다."}), 404

    order_detail.loan_status = "수거중"
    db.session.commit()

    return jsonify({"message": "반납 신청이 완료되었습니다.", "loan_status": order_detail.loan_status}), 200
