from models import db


class Ingredient(db.Model):
    __tablename__ = 'ingredients'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False, comment='食材名称')
    amount = db.Column(db.String(50), default='适量', comment='用量')
    type = db.Column(db.String(10), default='主料', comment='主料/辅料/调料')
    image = db.Column(db.String(500), default='', comment='食材图片')
    sort_order = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'amount': self.amount,
            'type': self.type,
            'image': self.image
        }
