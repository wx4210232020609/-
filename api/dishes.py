from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import optional_login, login_required
from models.dish import Dish
from models import db
from services.dish_service import (
    get_dish_list, get_dish_detail, get_recommend_dishes, get_hot_dishes
)
from services.cache import cache_get, cache_set, cache_delete, is_liked, mark_liked
from sqlalchemy import text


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
    """热门菜品（Redis 缓存 5 分钟）"""
    cache_key = 'api:dishes:hot'
    data = cache_get(cache_key)
    if data is None:
        data = get_hot_dishes()
        cache_set(cache_key, data, ttl=300)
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

    # Redis 去重：60秒内同一用户重复点赞拦截
    if is_liked(g.current_user.id, dish_id):
        return jsonify({'code': 200, 'data': {'like_count': dish.like_count}, 'msg': '已点赞'})

    # 原子更新 like_count
    db.session.execute(
        text('UPDATE dishes SET like_count = like_count + 1 WHERE id = :id'),
        {'id': dish_id}
    )
    mark_liked(g.current_user.id, dish_id, ttl=60)
    db.session.commit()
    db.session.refresh(dish)

    # 清除热门缓存让下次请求重新计算
    cache_delete('api:dishes:hot*')

    return jsonify({'code': 200, 'data': {'like_count': dish.like_count}, 'msg': '点赞成功'})
