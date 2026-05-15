const api = require('../../utils/api');
const app = getApp();

Page({
  data: {
    dish: null,
    isFavorited: false
  },

  onLoad(options) {
    this.dishId = options.id;
    this.loadDetail();
    this.recordHistory();
  },

  loadDetail() {
    api.get(`/dishes/${this.dishId}`).then(data => {
      this.setData({ dish: data, isFavorited: data.is_favorited });
    }).catch(() => {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  recordHistory() {
    if (app.globalData.isLogin) {
      api.post(`/history/${this.dishId}`).catch(() => {});
    }
  },

  onToggleFavorite() {
    if (!app.globalData.isLogin) {
      wx.showToast({ title: '请先登录', icon: 'none' });
      return;
    }
    api.post(`/favorites/${this.dishId}`).then(data => {
      this.setData({ isFavorited: data.is_favorited });
      wx.showToast({ title: data.is_favorited ? '已收藏' : '已取消', icon: 'none' });
    }).catch(err => {
      wx.showToast({ title: err.message, icon: 'none' });
    });
  },

  onShareAppMessage() {
    const dish = this.data.dish;
    return {
      title: `${dish.name} - 全国特色菜`,
      path: `/pages/detail/detail?id=${this.dishId}`,
      imageUrl: dish.cover_image || ''
    };
  }
});
