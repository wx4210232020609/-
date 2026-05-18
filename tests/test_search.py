"""搜索模块测试"""
import json


class TestSearch:
    def test_search_keyword(self, client):
        """关键词搜索"""
        resp = client.get('/api/v1/search?q=肉&page=1&page_size=10')
        data = resp.get_json()
        assert data['code'] == 200
        assert 'list' in data['data']

    def test_search_empty(self, client):
        """空搜索"""
        resp = client.get('/api/v1/search?q=')
        data = resp.get_json()
        assert data['code'] == 200
        assert data['data']['total'] == 0

    def test_search_by_ingredient(self, client):
        """按食材搜索"""
        resp = client.get('/api/v1/search?ingredients=豆腐')
        data = resp.get_json()
        assert data['code'] == 200

    def test_hot_tags(self, client):
        """热门标签"""
        resp = client.get('/api/v1/search/hot-tags')
        assert resp.get_json()['code'] == 200

    def test_search_ingredients(self, client):
        """食材名称搜索"""
        resp = client.get('/api/v1/search/ingredients?q=葱')
        assert resp.get_json()['code'] == 200


class TestCuisines:
    def test_list_all(self, client):
        """菜系列表"""
        resp = client.get('/api/v1/cuisines')
        data = resp.get_json()
        assert data['code'] == 200
        assert len(data['data']) >= 30

    def test_get_single(self, client):
        """单个菜系"""
        resp = client.get('/api/v1/cuisines/1')
        assert resp.get_json()['code'] == 200

    def test_get_nonexistent(self, client):
        """不存在的菜系"""
        resp = client.get('/api/v1/cuisines/999')
        assert resp.get_json()['code'] == 404
