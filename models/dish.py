from datetime import datetime, timezone
from models import db


class Dish(db.Model):
    __tablename__ = 'dishes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='菜品名称')
    cuisine_id = db.Column(db.Integer, db.ForeignKey('cuisines.id'), nullable=False)
    province = db.Column(db.String(50), default='', comment='所属省份')
    cover_image = db.Column(db.String(500), default='', comment='封面图')
    cooking_time = db.Column(db.Integer, default=30, comment='烹饪时长(分钟)')
    difficulty = db.Column(db.String(10), default='中等', comment='难度:简单/中等/困难')
    taste = db.Column(db.String(50), default='', comment='口味特点')
    description = db.Column(db.Text, default='', comment='菜品简介')
    tips = db.Column(db.Text, default='', comment='烹饪小贴士')
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    fav_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(10), default='上架', comment='上架/下架')
    is_featured = db.Column(db.Boolean, default=False, comment='是否推荐')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    ingredients = db.relationship('Ingredient', backref='dish', lazy='dynamic',
                                  order_by='Ingredient.sort_order')
    steps = db.relationship('Step', backref='dish', lazy='dynamic',
                            order_by='Step.step_number')

    __table_args__ = (
        db.Index('idx_dish_cuisine_status', 'cuisine_id', 'status'),
        db.Index('idx_dish_name', 'name'),
        db.Index('idx_dish_status_views', 'status', 'view_count'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'cuisine_id': self.cuisine_id,
            'cuisine_name': self.cuisine.name if self.cuisine else '',
            'province': self.province,
            'cover_image': self.cover_image,
            'cooking_time': self.cooking_time,
            'difficulty': self.difficulty,
            'taste': self.taste,
            'description': self.description,
            'tips': self.tips,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'fav_count': self.fav_count,
            'status': self.status,
            'is_featured': self.is_featured,
            'created_at': self.created_at.isoformat() if self.created_at else ''
        }

    def to_detail_dict(self):
        data = self.to_dict()
        data['ingredients'] = [ing.to_dict() for ing in self.ingredients]
        data['steps'] = [s.to_dict() for s in self.steps]
        return data
