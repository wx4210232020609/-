import requests
from datetime import datetime
from models import db
from models.user import User


def wechat_login(code, appid, secret):
    url = 'https://api.weixin.qq.com/sns/jscode2session'
    params = {
        'appid': appid,
        'secret': secret,
        'js_code': code,
        'grant_type': 'authorization_code'
    }
    resp = requests.get(url, params=params, timeout=10)
    data = resp.json()
    if 'errcode' in data and data['errcode'] != 0:
        return None, data.get('errmsg', '微信登录失败')
    return data, None


def get_or_create_user(openid, nickname='微信用户', avatar=''):
    from datetime import timezone
    user = User.query.filter_by(openid=openid).first()
    if user:
        user.last_login = datetime.now(timezone.utc)
        if user.nickname == '微信用户' or not user.nickname:
            user.nickname = nickname
        if not user.avatar and avatar:
            user.avatar = avatar
        db.session.add(user)
        db.session.commit()
        return user
    else:
        user = User(openid=openid, nickname=nickname, avatar=avatar)
        db.session.add(user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            # 并发时另一个请求可能已创建同 openid 用户，重新查询
            user = User.query.filter_by(openid=openid).first()
            if user:
                user.last_login = datetime.now(timezone.utc)
                db.session.commit()
                return user
            raise
        return user
