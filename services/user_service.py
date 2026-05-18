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
    user = User.query.filter_by(openid=openid).first()
    if user:
        user.last_login = datetime.utcnow()
        # 只在用户未自定义昵称时更新（首次微信登录或昵称仍为默认值时）
        if user.nickname == '微信用户' or not user.nickname:
            user.nickname = nickname
        # 只在用户无头像时更新
        if not user.avatar and avatar:
            user.avatar = avatar
    else:
        user = User(openid=openid, nickname=nickname, avatar=avatar)
    db.session.add(user)
    db.session.commit()
    return user
