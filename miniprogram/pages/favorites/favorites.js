const api = require('../../utils/api');

Page({
  data: {
    list: [],
    loading: true
  },

  onShow() {
    this.loadData();
  },

  loadData() {
    this.setData({ loading: true });
    api.get('/favorites', { page: 1, page_size: 50 }).then(data => {
      this.setData({ list: data.list, loading: false });
    }).catch(() => {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.detail.id}` });
  },

  onRemove(e) {
    const dishId = e.detail.id;
    api.post(`/favorites/${dishId}`).then(() => {
      wx.showToast({ title: '已取消', icon: 'none' });
      this.loadData();
    });
  }
});
