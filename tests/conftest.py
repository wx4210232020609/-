"""Pytest fixtures for API testing"""
import pytest
import json
from app import create_app
from models import db as _db


@pytest.fixture
def app():
    """创建测试 Flask 应用"""
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'mysql+pymysql://root:123456@localhost:3306/recipe_app?charset=utf8mb4',
        'WECHAT_APPID': 'your-appid',
        'WECHAT_SECRET': 'your-secret',
        'JWT_SECRET': 'test-jwt-secret',
        'JWT_EXPIRATION_HOURS': 72,
    })
    return app


@pytest.fixture
def client(app):
    """测试客户端"""
    return app.test_client()


@pytest.fixture
def auth_token(client):
    """注册一个测试用户并返回 token"""
    resp = client.post('/api/v1/auth/register',
                       data=json.dumps({'username': '__testuser__', 'password': 'test123456'}),
                       content_type='application/json')
    data = resp.get_json()
    if data['code'] == 200:
        return data['data']['token']
    # 如果已存在则登录
    resp = client.post('/api/v1/auth/login-password',
                       data=json.dumps({'username': '__testuser__', 'password': 'test123456'}),
                       content_type='application/json')
    return resp.get_json()['data']['token']


@pytest.fixture
def auth_header(auth_token):
    """带 token 的请求头"""
    return {'Authorization': f'Bearer {auth_token}'}
