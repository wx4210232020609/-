from datetime import datetime, timezone
from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import optional_login, login_required
from models.dish import Dish
from models import db
from services.dish_service import (
    get_dish_list, get_dish_detail, get_recommend_dishes, get_hot_dishes
)
from sqlalchemy import text

_like_cache = {}  # {(user_id, dish_id): timestamp}
_like_cache_limit = 10000


@api_bp.route('/dishes', methods=['GET'])
def list_dishes():
    cuisine_id = request.args.get('cuisine_id', type=int)
    page = max(request.args.get('page', 1, type=int), 1)
    page_size = min(request.args.get('page_size', 20, type=int), 100)
    sort = request.args.get('sort', type=str)
    result = get_dish_list(cuisine_id=cuisine_id, page=page, page_size=page_size, sort=sort)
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


@api_bp.route('/dishes/<int:dish_id>/like', methods=['POST'])
@login_required
def like_dish(dish_id):
    dish = Dish.query.get(dish_id)
    if not dish or dish.status != '上架':
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404

    key = (g.current_user.id, dish_id)
    now = datetime.now(timezone.utc)
    if key in _like_cache:
        elapsed = (now - _like_cache[key]).total_seconds()
        if elapsed < 60:
            return jsonify({'code': 200, 'data': {'like_count': dish.like_count}, 'msg': '已点赞'})

    # 原子更新 like_count，避免竞态条件
    db.session.execute(
        text('UPDATE dishes SET like_count = like_count + 1 WHERE id = :id'),
        {'id': dish_id}
    )
    _like_cache[key] = now

    # 限制缓存大小，防止内存泄漏
    if len(_like_cache) > _like_cache_limit:
        oldest = sorted(_like_cache.items(), key=lambda x: x[1])[:1000]
        for k in [k for k, _ in oldest]:
            del _like_cache[k]

    db.session.commit()
    # 刷新以获取最新值
    db.session.refresh(dish)
    return jsonify({'code': 200, 'data': {'like_count': dish.like_count}, 'msg': '点赞成功'})
