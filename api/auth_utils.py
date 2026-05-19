import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify, g, current_app
from models import db
from models.user import User


def create_token(user_id):
    config = current_app.config
    payload = {
        'user_id': user_id,
        'exp': datetime.now(timezone.utc) + timedelta(hours=config['JWT_EXPIRATION_HOURS']),
        'iat': datetime.now(timezone.utc)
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
            user = db.session.get(User, payload['user_id'])
            if not user:
                return jsonify({'code': 401, 'msg': '用户不存在'}), 401
            g.current_user = user

            # 如果 token 距过期不足1小时，标记需要刷新
            exp = datetime.fromtimestamp(payload['exp'], tz=timezone.utc)
            if exp - datetime.now(timezone.utc) < timedelta(hours=1):
                g.needs_new_token = user.id
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 401, 'msg': '登录已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 401, 'msg': '无效的登录凭证'}), 401

        resp = f(*args, **kwargs)
        # 如果是 tuple (response, status_code)，转换为 Response
        if isinstance(resp, tuple):
            from flask import make_response
            resp = make_response(*resp)

        if g.pop('needs_new_token', None):
            if not isinstance(resp, tuple):
                resp.headers['X-New-Token'] = create_token(user.id)
        return resp
    return decorated


def optional_login(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        g.current_user = None
        if token:
            try:
                payload = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
                g.current_user = db.session.get(User, payload['user_id'])
            except Exception:
                pass
        return f(*args, **kwargs)
    return decorated
