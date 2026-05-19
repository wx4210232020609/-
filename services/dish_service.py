from models.dish import Dish
from models.favorite import Favorite
from models import db
from sqlalchemy import text, func


def get_dish_list(cuisine_id=None, page=1, page_size=20, sort=None):
    query = Dish.query.filter_by(status='上架')
    if cuisine_id:
        query = query.filter_by(cuisine_id=cuisine_id)

    if sort == 'popular':
        query = query.order_by((Dish.fav_count + Dish.like_count).desc(), Dish.id.desc())
    elif sort == 'featured':
        query = query.filter_by(is_featured=True)
        query = query.order_by(Dish.id.desc())
    else:
        query = query.order_by(Dish.id.desc())

    total = query.count()
    dishes = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        'list': [d.to_dict() for d in dishes],
        'total': total,
        'page': page,
        'page_size': page_size,
        'total_pages': (total + page_size - 1) // page_size
    }


def get_dish_detail(dish_id, user=None):
    dish = db.session.get(Dish, dish_id)
    if not dish or dish.status != '上架':
        return None

    # 原子更新 view_count，避免竞态条件
    db.session.execute(
        text('UPDATE dishes SET view_count = view_count + 1 WHERE id = :id'),
        {'id': dish_id}
    )
    db.session.commit()
    db.session.refresh(dish)

    data = dish.to_detail_dict()
    if user:
        fav = Favorite.query.filter_by(user_id=user.id, dish_id=dish_id).first()
        data['is_favorited'] = fav is not None
    else:
        data['is_favorited'] = False
    return data


def get_recommend_dishes(count=6):
    """数据库级别随机选取推荐菜品，避免全量加载到内存"""
    featured = Dish.query.filter_by(status='上架', is_featured=True) \
        .order_by(func.random()).limit(count).all()
    if len(featured) >= count:
        return [d.to_dict() for d in featured]
    remaining = count - len(featured)
    others = Dish.query.filter_by(status='上架', is_featured=False) \
        .order_by(func.random()).limit(remaining).all()
    selected = featured + others
    import random
    random.shuffle(selected)
    return [d.to_dict() for d in selected]


def get_hot_dishes(count=10):
    dishes = Dish.query.filter_by(status='上架').order_by(
        Dish.is_featured.desc(),
        (Dish.fav_count + Dish.like_count).desc(),
        Dish.view_count.desc()
    ).limit(count).all()
    return [d.to_dict() for d in dishes]


def refresh_featured_dishes(count=8):
    """后台刷新推荐：事务包裹确保一致性"""
    import random
    Dish.query.update({'is_featured': False}, synchronize_session=False)
    dishes = Dish.query.filter_by(status='上架').all()
    if not dishes:
        db.session.commit()
        return 0
    selected = random.sample(dishes, min(count, len(dishes)))
    for d in selected:
        d.is_featured = True
    db.session.commit()
    return len(selected)
