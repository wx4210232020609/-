from datetime import datetime, timezone
from models import db


class Cuisine(db.Model):
    __tablename__ = 'cuisines'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False, comment='菜系名称')
    province = db.Column(db.String(50), nullable=False, comment='所属省份')
    description = db.Column(db.String(500), default='', comment='菜系简介')
    icon = db.Column(db.String(200), default='', comment='图标')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    dishes = db.relationship('Dish', backref='cuisine', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'province': self.province,
            'description': self.description,
            'icon': self.icon,
            'sort_order': self.sort_order,
            'dish_count': self.dishes.filter_by(status='上架').count()
        }
