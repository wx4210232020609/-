from flask import jsonify
from api import api_bp
from models.cuisine import Cuisine


@api_bp.route('/cuisines', methods=['GET'])
def get_cuisines():
    cuisines = Cuisine.query.order_by(Cuisine.sort_order).all()
    return jsonify({
        'code': 200,
        'data': [c.to_dict() for c in cuisines]
    })


@api_bp.route('/cuisines/<int:cuisine_id>', methods=['GET'])
def get_cuisine(cuisine_id):
    cuisine = Cuisine.query.get(cuisine_id)
    if not cuisine:
        return jsonify({'code': 404, 'msg': '菜系不存在'}), 404
    return jsonify({
        'code': 200,
        'data': cuisine.to_dict()
    })
