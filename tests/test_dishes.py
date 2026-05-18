"""菜品相关 API 测试"""
import json


class TestDishList:
    def test_list_all(self, client):
        """获取菜品列表"""
        resp = client.get('/api/v1/dishes?page=1&page_size=5')
        data = resp.get_json()
        assert data['code'] == 200
        assert 'list' in data['data']
        assert data['data']['page'] == 1

    def test_list_by_cuisine(self, client):
        """按菜系筛选"""
        resp = client.get('/api/v1/dishes?cuisine_id=1&page=1&page_size=10')
        data = resp.get_json()
        assert data['code'] == 200

    def test_list_invalid_page(self, client):
        """无效页码"""
        resp = client.get('/api/v1/dishes?page=-1')
        data = resp.get_json()
        assert data['code'] == 200  # 应该有兜底

    def test_list_sort_popular(self, client):
        """按热度排序"""
        resp = client.get('/api/v1/dishes?sort=popular')
        assert resp.get_json()['code'] == 200


class TestDishDetail:
    def test_get_existing_dish(self, client):
        """获取存在的菜品详情"""
        resp = client.get('/api/v1/dishes/2')
        data = resp.get_json()
        assert data['code'] == 200
        assert 'name' in data['data']
        assert 'ingredients' in data['data']
        assert 'steps' in data['data']

    def test_get_nonexistent_dish(self, client):
        """获取不存在的菜品"""
        resp = client.get('/api/v1/dishes/99999')
        assert resp.get_json()['code'] == 404


class TestRecommendAndHot:
    def test_recommend(self, client):
        """推荐菜品"""
        resp = client.get('/api/v1/dishes/recommend')
        assert resp.get_json()['code'] == 200

    def test_hot(self, client):
        """热门菜品"""
        resp = client.get('/api/v1/dishes/hot')
        data = resp.get_json()
        assert data['code'] == 200
        assert len(data['data']) <= 10


class TestLike:
    def test_like_requires_auth(self, client):
        """点赞需要登录"""
        resp = client.post('/api/v1/dishes/2/like')
        assert resp.get_json()['code'] == 401

    def test_like_dish(self, client, auth_header):
        """点赞菜品"""
        resp = client.post('/api/v1/dishes/2/like', headers=auth_header)
        data = resp.get_json()
        assert data['code'] == 200
        assert 'like_count' in data['data']

    def test_like_nonexistent(self, client, auth_header):
        """点赞不存在的菜品"""
        resp = client.post('/api/v1/dishes/99999/like', headers=auth_header)
        assert resp.get_json()['code'] == 404
