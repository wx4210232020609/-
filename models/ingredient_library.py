"""共享食材库 - 主料/辅料/调料可跨菜谱复用"""
from models import db


class IngredientLibrary(db.Model):
    __tablename__ = 'ingredient_library'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, unique=True, comment='食材名称')
    category = db.Column(db.String(10), default='主料', comment='主料/辅料/调料')
    image = db.Column(db.String(500), default='', comment='食材图片')
    description = db.Column(db.String(200), default='', comment='简介')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'image': self.image,
            'description': self.description
        }
