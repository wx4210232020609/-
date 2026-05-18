"""收藏和历史模块测试"""
import json


class TestFavorites:
    def test_list_requires_auth(self, client):
        """收藏列表需要登录"""
        resp = client.get('/api/v1/favorites')
        assert resp.get_json()['code'] == 401

    def test_list_favorites(self, client, auth_header):
        """获取收藏列表"""
        resp = client.get('/api/v1/favorites', headers=auth_header)
        data = resp.get_json()
        assert data['code'] == 200
        assert 'list' in data['data']
        assert 'total' in data['data']

    def test_toggle_favorite(self, client, auth_header):
        """收藏/取消收藏"""
        resp = client.post('/api/v1/favorites/2', headers=auth_header)
        data = resp.get_json()
        assert data['code'] == 200
        assert 'is_favorited' in data['data']


class TestHistory:
    def test_list_requires_auth(self, client):
        """浏览历史需要登录"""
        resp = client.get('/api/v1/history')
        assert resp.get_json()['code'] == 401

    def test_record_history(self, client, auth_header):
        """记录浏览"""
        resp = client.post('/api/v1/history/2', headers=auth_header)
        assert resp.get_json()['code'] == 200

    def test_list_history(self, client, auth_header):
        """获取历史列表"""
        resp = client.get('/api/v1/history', headers=auth_header)
        assert resp.get_json()['code'] == 200
