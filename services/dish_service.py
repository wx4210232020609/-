from models.dish import Dish
from models.favorite import Favorite


def get_dish_list(cuisine_id=None, page=1, page_size=20):
    query = Dish.query.filter_by(status='上架')
    if cuisine_id:
        query = query.filter_by(cuisine_id=cuisine_id)
    total = query.count()
    dishes = query.order_by(Dish.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        'list': [d.to_dict() for d in dishes],
        'total': total,
        'page': page,
        'page_size': page_size,
        'total_pages': (total + page_size - 1) // page_size
    }


def get_dish_detail(dish_id, user=None):
    dish = Dish.query.get(dish_id)
    if not dish or dish.status != '上架':
        return None
    dish.view_count += 1
    from models import db
    db.session.add(dish)
    data = dish.to_detail_dict()
    if user:
        fav = Favorite.query.filter_by(user_id=user.id, dish_id=dish_id).first()
        data['is_favorited'] = fav is not None
    else:
        data['is_favorited'] = False
    return data


def get_recommend_dishes(count=6):
    import random
    dishes = Dish.query.filter_by(status='上架').all()
    selected = random.sample(dishes, min(count, len(dishes)))
    return [d.to_dict() for d in selected]


def get_hot_dishes(count=10):
    dishes = Dish.query.filter_by(status='上架').order_by(Dish.view_count.desc()).limit(count).all()
    return [d.to_dict() for d in dishes]
