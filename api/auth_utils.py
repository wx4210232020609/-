import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g, current_app
from models.user import User


def create_token(user_id):
    config = current_app.config
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=config['JWT_EXPIRATION_HOURS']),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, config['JWT_SECRET'], algorithm='HS256')


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'code': 401, 'msg': '请先登录'}), 401
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
            user = User.query.get(payload['user_id'])
            if not user:
                return jsonify({'code': 401, 'msg': '用户不存在'}), 401
            g.current_user = user
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 401, 'msg': '登录已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 401, 'msg': '无效的登录凭证'}), 401
        return f(*args, **kwargs)
    return decorated


def optional_login(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        g.current_user = None
        if token:
            try:
                payload = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
                g.current_user = User.query.get(payload['user_id'])
            except Exception:
                pass
        return f(*args, **kwargs)
    return decorated
