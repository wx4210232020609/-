"""认证模块测试"""
import json


class TestRegister:
    def test_register_success(self, client):
        """正常注册"""
        import time
        name = f'_rtest_{int(time.time())}'
        resp = client.post('/api/v1/auth/register',
                          data=json.dumps({'username': name, 'password': 'pass123'}),
                          content_type='application/json')
        data = resp.get_json()
        assert data['code'] == 200
        assert 'token' in data['data']
        assert data['data']['user']['username'] == name

    def test_register_duplicate(self, client):
        """重复注册"""
        resp = client.post('/api/v1/auth/register',
                          data=json.dumps({'username': '__testuser__', 'password': 'test123456'}),
                          content_type='application/json')
        assert resp.get_json()['code'] == 400

    def test_register_empty_fields(self, client):
        """空字段"""
        resp = client.post('/api/v1/auth/register',
                          data=json.dumps({'username': '', 'password': ''}),
                          content_type='application/json')
        assert resp.get_json()['code'] == 400

    def test_register_short_password(self, client):
        """密码太短"""
        resp = client.post('/api/v1/auth/register',
                          data=json.dumps({'username': 'abc', 'password': '123'}),
                          content_type='application/json')
        assert resp.get_json()['code'] == 400


class TestLogin:
    def test_login_success(self, client, auth_token):
        """密码登录（使用已在auth_token fixture中注册的用户）"""
        resp = client.post('/api/v1/auth/login-password',
                          data=json.dumps({'username': '__testuser__', 'password': 'test123456'}),
                          content_type='application/json')
        data = resp.get_json()
        assert data['code'] == 200
        assert 'token' in data['data']

    def test_login_wrong_password(self, client):
        """密码错误"""
        resp = client.post('/api/v1/auth/login-password',
                          data=json.dumps({'username': '__testuser__', 'password': 'wrong'}),
                          content_type='application/json')
        assert resp.get_json()['code'] == 401

    def test_login_user_not_exist(self, client):
        """用户不存在"""
        resp = client.post('/api/v1/auth/login-password',
                          data=json.dumps({'username': 'nobody_xyz', 'password': '123456'}),
                          content_type='application/json')
        assert resp.get_json()['code'] == 401


class TestProfile:
    def test_get_profile_unauthorized(self, client):
        """未登录获取资料"""
        resp = client.get('/api/v1/user/profile')
        assert resp.get_json()['code'] == 401

    def test_get_profile(self, client, auth_header):
        """登录后获取资料"""
        resp = client.get('/api/v1/user/profile', headers=auth_header)
        assert resp.get_json()['code'] == 200

    def test_update_nickname(self, client, auth_header):
        """修改昵称"""
        resp = client.put('/api/v1/user/profile',
                         data=json.dumps({'nickname': '新昵称'}),
                         content_type='application/json',
                         headers=auth_header)
        assert resp.get_json()['code'] == 200
        assert resp.get_json()['data']['nickname'] == '新昵称'
