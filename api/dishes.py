from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import optional_login
from services.dish_service import (
    get_dish_list, get_dish_detail, get_recommend_dishes, get_hot_dishes
)


@api_bp.route('/dishes', methods=['GET'])
def list_dishes():
    cuisine_id = request.args.get('cuisine_id', type=int)
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    result = get_dish_list(cuisine_id=cuisine_id, page=page, page_size=page_size)
    return jsonify({'code': 200, 'data': result})


@api_bp.route('/dishes/recommend', methods=['GET'])
def recommend_dishes():
    data = get_recommend_dishes()
    return jsonify({'code': 200, 'data': data})


@api_bp.route('/dishes/hot', methods=['GET'])
def hot_dishes():
    data = get_hot_dishes()
    return jsonify({'code': 200, 'data': data})


@api_bp.route('/dishes/<int:dish_id>', methods=['GET'])
@optional_login
def dish_detail(dish_id):
    data = get_dish_detail(dish_id, user=g.current_user)
    if not data:
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404
    return jsonify({'code': 200, 'data': data})
