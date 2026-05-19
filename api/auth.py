from flask import jsonify, request, current_app, g
from api import api_bp
from api.auth_utils import create_token, login_required
from services.user_service import wechat_login, get_or_create_user
from models.user import User
from models import db


@api_bp.route('/auth/register', methods=['POST'])
def register():
    """账号密码注册"""
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    if not username or not password:
        return jsonify({'code': 400, 'msg': '账号和密码不能为空'}), 400
    if len(username) < 2 or len(username) > 20:
        return jsonify({'code': 400, 'msg': '账号长度2-20个字符'}), 400
    if len(password) < 6:
        return jsonify({'code': 400, 'msg': '密码至少6位'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'code': 400, 'msg': '该账号已被注册'}), 400

    user = User(username=username, nickname=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_token(user.id)
    return jsonify({
        'code': 200,
        'data': {'token': token, 'user': user.to_dict()},
        'msg': '注册成功'
    })


@api_bp.route('/auth/login-password', methods=['POST'])
def login_password():
    """账号密码登录"""
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    if not username or not password:
        return jsonify({'code': 400, 'msg': '账号和密码不能为空'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.password_hash:
        return jsonify({'code': 401, 'msg': '账号不存在'}), 401
    if not user.check_password(password):
        return jsonify({'code': 401, 'msg': '密码错误'}), 401

    token = create_token(user.id)
    return jsonify({
        'code': 200,
        'data': {'token': token, 'user': user.to_dict()},
        'msg': '登录成功'
    })


@api_bp.route('/auth/login', methods=['POST'])
def login():
    """微信授权登录"""
    data = request.get_json() or {}
    code = data.get('code')
    nickname = data.get('nickname', '微信用户')
    avatar = data.get('avatar', '')

    if not code:
        return jsonify({'code': 400, 'msg': '缺少登录凭证code'}), 400

    config = current_app.config
    try:
        wx_data, error = wechat_login(code, config['WECHAT_APPID'], config['WECHAT_SECRET'])
    except Exception:
        return jsonify({'code': 500, 'msg': '微信服务暂不可用，请稍后重试'}), 500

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
        'data': {'token': token, 'user': user.to_dict()},
        'msg': '登录成功'
    })


@api_bp.route('/auth/bind-wechat', methods=['POST'])
@login_required
def bind_wechat():
    """已登录用户绑定微信号"""
    data = request.get_json() or {}
    code = data.get('code')

    if not code:
        return jsonify({'code': 400, 'msg': '缺少登录凭证code'}), 400

    if g.current_user.openid:
        return jsonify({'code': 400, 'msg': '已绑定过微信号'}), 400

    config = current_app.config
    try:
        wx_data, error = wechat_login(code, config['WECHAT_APPID'], config['WECHAT_SECRET'])
    except Exception:
        return jsonify({'code': 500, 'msg': '微信服务暂不可用，请稍后重试'}), 500

    if error:
        if config['WECHAT_APPID'] == 'your-appid':
            openid = f"dev_{code}"
        else:
            return jsonify({'code': 500, 'msg': f'微信登录失败: {error}'}), 500
    else:
        openid = wx_data['openid']

    # 检查该 openid 是否已被其他账号绑定
    existing = User.query.filter_by(openid=openid).first()
    if existing and existing.id != g.current_user.id:
        return jsonify({'code': 400, 'msg': '该微信号已绑定其他账号'}), 400

    g.current_user.openid = openid
    db.session.add(g.current_user)
    db.session.commit()

    return jsonify({
        'code': 200,
        'data': {'user': g.current_user.to_dict()},
        'msg': '微信绑定成功'
    })


@api_bp.route('/upload/avatar', methods=['POST'])
@login_required
def upload_avatar():
    """上传用户头像"""
    from flask import current_app
    from services.upload_service import save_upload
    from models import db

    file = request.files.get('file')
    if not file:
        return jsonify({'code': 400, 'msg': '请选择图片'}), 400

    url, error = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                             current_app.config['ALLOWED_EXTENSIONS'])
    if error:
        return jsonify({'code': 400, 'msg': error}), 400

    # 删除旧头像文件
    if g.current_user.avatar and g.current_user.avatar.startswith('/static/uploads/'):
        from services.upload_service import delete_upload
        delete_upload(g.current_user.avatar, current_app.config['UPLOAD_FOLDER'])

    g.current_user.avatar = url
    db.session.add(g.current_user)
    db.session.commit()
    return jsonify({'code': 200, 'data': {'avatar': url}, 'msg': '头像上传成功'})


@api_bp.route('/user/profile', methods=['GET'])
@login_required
def get_profile():
    return jsonify({
        'code': 200,
        'data': g.current_user.to_dict()
    })


@api_bp.route('/user/profile', methods=['PUT'])
@login_required
def update_profile():
    data = request.get_json() or {}
    if 'nickname' in data:
        g.current_user.nickname = data['nickname'].strip() or g.current_user.nickname
    if 'avatar' in data:
        g.current_user.avatar = data['avatar'].strip()
    db.session.add(g.current_user)
    db.session.commit()
    return jsonify({'code': 200, 'data': g.current_user.to_dict(), 'msg': '更新成功'})


@api_bp.route('/user/password', methods=['PUT'])
@login_required
def change_password():
    """修改密码"""
    data = request.get_json() or {}
    old_pw = data.get('old_password', '')
    new_pw = data.get('new_password', '')

    if not old_pw or not new_pw:
        return jsonify({'code': 400, 'msg': '请填写旧密码和新密码'}), 400
    if len(new_pw) < 6:
        return jsonify({'code': 400, 'msg': '新密码至少6位'}), 400

    if not g.current_user.password_hash:
        return jsonify({'code': 400, 'msg': '当前账号未设置密码（仅微信登录），请先绑定账号'}), 400
    if not g.current_user.check_password(old_pw):
        return jsonify({'code': 400, 'msg': '旧密码错误'}), 400

    g.current_user.set_password(new_pw)
    db.session.add(g.current_user)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '密码修改成功'})
