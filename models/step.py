from models import db


class Step(db.Model):
    __tablename__ = 'steps'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    step_number = db.Column(db.Integer, nullable=False, comment='步骤序号')
    content = db.Column(db.Text, nullable=False, comment='步骤内容')
    image = db.Column(db.String(500), default='', comment='步骤图片')

    def to_dict(self):
        return {
            'id': self.id,
            'step_number': self.step_number,
            'content': self.content,
            'image': self.image
        }
