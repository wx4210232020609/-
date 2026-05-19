from datetime import datetime, timezone
from models import db


class Favorite(db.Model):
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    dish = db.relationship('Dish')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'dish_id', name='uq_fav_user_dish'),
        db.Index('idx_fav_user', 'user_id', 'dish_id'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'dish_id': self.dish_id,
            'created_at': self.created_at.isoformat() if self.created_at else '',
            'dish': self.dish.to_dict() if self.dish else None
        }
