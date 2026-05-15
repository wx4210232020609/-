from flask import jsonify, request, current_app
from api import api_bp
from api.auth_utils import create_token, login_required
from services.user_service import wechat_login, get_or_create_user


@api_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    code = data.get('code')
    nickname = data.get('nickname', '微信用户')
    avatar = data.get('avatar', '')

    if not code:
        return jsonify({'code': 400, 'msg': '缺少登录凭证code'}), 400

    config = current_app.config
    wx_data, error = wechat_login(code, config['WECHAT_APPID'], config['WECHAT_SECRET'])

    if error:
        if config['WECHAT_APPID'] == 'your-appid':
            openid = f"dev_{code}"
        else:
            return jsonify({'code': 500, 'msg': f'微信登录失败: {error}'}), 500
    else:
        openid = wx_data['openid']

    user = get_or_create_user(openid, nickname, avatar)
    token = create_token(user.id)

    return jsonify({
        'code': 200,
        'data': {
            'token': token,
            'user': user.to_dict()
        },
        'msg': '登录成功'
    })


@api_bp.route('/user/profile', methods=['GET'])
@login_required
def get_profile():
    from flask import g
    return jsonify({
        'code': 200,
        'data': g.current_user.to_dict()
    })
