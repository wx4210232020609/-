from datetime import datetime, timezone
from models import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    openid = db.Column(db.String(100), unique=True, nullable=True, comment='微信openid')
    username = db.Column(db.String(50), unique=True, nullable=True, comment='登录账号')
    password_hash = db.Column(db.String(255), nullable=True, comment='密码哈希')
    nickname = db.Column(db.String(100), default='微信用户', comment='昵称')
    avatar = db.Column(db.String(500), default='', comment='头像')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username or '',
            'nickname': self.nickname,
            'avatar': self.avatar,
            'has_wechat': bool(self.openid),
            'created_at': self.created_at.isoformat() if self.created_at else ''
        }
