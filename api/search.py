from flask import jsonify, request
from sqlalchemy import or_
from api import api_bp
from models.dish import Dish
from models.cuisine import Cuisine


@api_bp.route('/search/ingredients', methods=['GET'])
def search_ingredients():
    """搜索食材名称（模糊匹配），返回去重后的食材名列表"""
    from models.ingredient import Ingredient
    from sqlalchemy import distinct

    q = request.args.get('q', '').strip()
    query = Ingredient.query.with_entities(distinct(Ingredient.name))
    if q:
        query = query.filter(Ingredient.name.like(f'%{q}%'))
    names = [row[0] for row in query.order_by(Ingredient.name).limit(50).all()]
    return jsonify({'code': 200, 'data': {'list': names}})


@api_bp.route('/search', methods=['GET'])
def search():
    q = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    page_size = min(request.args.get('page_size', 20, type=int), 50)
    ingredients = request.args.get('ingredients', '').strip()
    q = q[:100] if len(q) > 100 else q  # 限制搜索词长度

    if not q and not ingredients:
        return jsonify({'code': 200, 'data': {'list': [], 'total': 0}})

    query = Dish.query.filter_by(status='上架')

    # 按食材筛选
    if ingredients:
        from models.ingredient import Ingredient
        ingredient_names = [i.strip() for i in ingredients.split(',') if i.strip()]
        if ingredient_names:
            dish_ids = Ingredient.query.filter(
                Ingredient.name.in_(ingredient_names)
            ).with_entities(Ingredient.dish_id)
            query = query.filter(Dish.id.in_(dish_ids))

    if q:
        cuisine_ids = Cuisine.query.filter(Cuisine.name.like(f'%{q}%')).with_entities(Cuisine.id)
        query = query.filter(or_(
            Dish.name.like(f'%{q}%'),
            Dish.province.like(f'%{q}%'),
            Dish.cuisine_id.in_(cuisine_ids)
        ))

    total = query.count()
    dishes = query.order_by(Dish.view_count.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return jsonify({
        'code': 200,
        'data': {
            'list': [d.to_dict() for d in dishes],
            'total': total,
            'total_pages': (total + page_size - 1) // page_size,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/search/hot-tags', methods=['GET'])
def hot_search_tags():
    """热门搜索标签（Redis 缓存 10 分钟）"""
    from services.cache import cache_get, cache_set
    cache_key = 'api:search:hot-tags'
    data = cache_get(cache_key)
    if data is not None:
        return jsonify({'code': 200, 'data': data})

    from models.dish import Dish
    from models.cuisine import Cuisine
    tags = [
        {'name': '全国名菜', 'type': 'all'},
        {'name': '家乡特色菜', 'type': 'all'},
        {'name': '新手菜', 'type': 'dish'},
        {'name': '快手菜', 'type': 'dish'},
    ]

    # 添加当前推荐的菜名和菜系
    featured = Dish.query.filter_by(is_featured=True, status='上架').limit(3).all()
    for d in featured:
        tags.append({'name': d.name, 'type': 'dish'})
        if d.cuisine:
            tags.append({'name': d.cuisine.name, 'type': 'cuisine'})

    cache_set(cache_key, tags, ttl=600)
    return jsonify({'code': 200, 'data': tags})
