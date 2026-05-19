from flask import jsonify, request
from api import api_bp
from models import db
from models.cuisine import Cuisine
from services.cache import cache_get, cache_set


@api_bp.route('/cuisines', methods=['GET'])
def get_cuisines():
    """菜系列表（Redis 缓存 10 分钟）"""
    cache_key = 'api:cuisines:list'
    data = cache_get(cache_key)
    if data is None:
        cuisines = Cuisine.query.order_by(Cuisine.sort_order).all()
        data = [c.to_dict() for c in cuisines]
        cache_set(cache_key, data, ttl=600)
    return jsonify({'code': 200, 'data': data})


@api_bp.route('/cuisines/<int:cuisine_id>', methods=['GET'])
def get_cuisine(cuisine_id):
    cuisine = db.session.get(Cuisine, cuisine_id)
    if not cuisine:
        return jsonify({'code': 404, 'msg': '菜系不存在'}), 404
    return jsonify({
        'code': 200,
        'data': cuisine.to_dict()
    })


@api_bp.route('/ingredient-library', methods=['GET'])
def get_ingredient_library():
    from models.ingredient_library import IngredientLibrary
    category = request.args.get('category', '')
    search = request.args.get('q', '')
    q = IngredientLibrary.query
    if category:
        q = q.filter_by(category=category)
    if search:
        q = q.filter(IngredientLibrary.name.like(f'%{search}%'))
    items = q.order_by(IngredientLibrary.category, IngredientLibrary.name).limit(50).all()
    return jsonify({'code': 200, 'data': [item.to_dict() for item in items]})
