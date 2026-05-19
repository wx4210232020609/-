from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import login_required
from models import db
from models.favorite import Favorite
from models.browse_history import BrowseHistory
from models.dish import Dish
from sqlalchemy import text
from sqlalchemy.orm import joinedload


@api_bp.route('/favorites', methods=['GET'])
@login_required
def get_favorites():
    page = request.args.get('page', 1, type=int)
    page_size = min(request.args.get('page_size', 20, type=int), 50)
    query = Favorite.query.filter_by(user_id=g.current_user.id) \
        .options(joinedload(Favorite.dish).joinedload(Dish.cuisine))
    total = query.count()
    favorites = query.order_by(Favorite.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    return jsonify({
        'code': 200,
        'data': {
            'list': [f.to_dict() for f in favorites],
            'total': total,
            'total_pages': (total + page_size - 1) // page_size,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/favorites/<int:dish_id>', methods=['POST'])
@login_required
def toggle_favorite(dish_id):
    dish = db.session.get(Dish, dish_id)
    if not dish or dish.status != '上架':
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404

    fav = Favorite.query.filter_by(user_id=g.current_user.id, dish_id=dish_id).first()
    if fav:
        db.session.delete(fav)
        # 原子更新 fav_count，避免竞态条件
        db.session.execute(
            text('UPDATE dishes SET fav_count = GREATEST(fav_count - 1, 0) WHERE id = :id'),
            {'id': dish_id}
        )
        db.session.commit()
        return jsonify({'code': 200, 'data': {'is_favorited': False}, 'msg': '已取消收藏'})
    else:
        fav = Favorite(user_id=g.current_user.id, dish_id=dish_id)
        db.session.add(fav)
        try:
            db.session.flush()
        except Exception:
            db.session.rollback()
            return jsonify({'code': 400, 'msg': '已收藏过了'}), 400
        # 原子更新 fav_count
        db.session.execute(
            text('UPDATE dishes SET fav_count = fav_count + 1 WHERE id = :id'),
            {'id': dish_id}
        )
        db.session.commit()
        return jsonify({'code': 200, 'data': {'is_favorited': True}, 'msg': '收藏成功'})


@api_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    page = request.args.get('page', 1, type=int)
    page_size = min(request.args.get('page_size', 20, type=int), 50)
    subquery = db.session.query(
        BrowseHistory.dish_id,
        db.func.max(BrowseHistory.created_at).label('max_created')
    ).filter(BrowseHistory.user_id == g.current_user.id).group_by(BrowseHistory.dish_id).subquery()
    query = BrowseHistory.query.join(
        subquery,
        db.and_(
            BrowseHistory.dish_id == subquery.c.dish_id,
            BrowseHistory.created_at == subquery.c.max_created
        )
    ).filter(BrowseHistory.user_id == g.current_user.id) \
    .options(joinedload(BrowseHistory.dish).joinedload(Dish.cuisine))
    total = query.count()
    histories = query.order_by(BrowseHistory.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    return jsonify({
        'code': 200,
        'data': {
            'list': [h.to_dict() for h in histories],
            'total': total,
            'total_pages': (total + page_size - 1) // page_size,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/history', methods=['DELETE'])
@login_required
def clear_history():
    """清除全部浏览历史"""
    BrowseHistory.query.filter_by(user_id=g.current_user.id).delete()
    db.session.commit()
    return jsonify({'code': 200, 'msg': '浏览历史已清空'})


@api_bp.route('/history/<int:dish_id>', methods=['POST'])
@login_required
def record_history(dish_id):
    dish = db.session.get(Dish, dish_id)
    if not dish:
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404
    history = BrowseHistory(user_id=g.current_user.id, dish_id=dish_id)
    db.session.add(history)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已记录浏览'})
