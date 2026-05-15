from flask import jsonify, request
from sqlalchemy import or_
from api import api_bp
from models.dish import Dish
from models.cuisine import Cuisine


@api_bp.route('/search', methods=['GET'])
def search():
    q = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)

    if not q:
        return jsonify({'code': 200, 'data': {'list': [], 'total': 0}})

    query = Dish.query.filter_by(status='上架')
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
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/search/hot-tags', methods=['GET'])
def hot_search_tags():
    tags = [
        {'name': '全国名菜', 'type': 'all'},
        {'name': '麻婆豆腐', 'type': 'dish'},
        {'name': '川菜', 'type': 'cuisine'},
        {'name': '广东', 'type': 'province'},
        {'name': '家乡特色菜', 'type': 'all'},
        {'name': '新手菜', 'type': 'dish'},
        {'name': '快手菜', 'type': 'dish'},
        {'name': '粤菜', 'type': 'cuisine'},
    ]
    return jsonify({'code': 200, 'data': tags})
