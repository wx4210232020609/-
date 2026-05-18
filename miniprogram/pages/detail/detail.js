const api = require('../../utils/api');
const auth = require('../../utils/auth');
const { resolveImage } = api;

Page({
  data: {
    dish: null,
    isFavorited: false,
    loading: true
  },

  onLoad(options) {
    this.dishId = options.id;
    this.loadDetail();
    if (auth.isLoggedIn()) {
      api.post(`/history/${this.dishId}`).catch(() => {});
    }
  },

  loadDetail() {
    this.setData({ loading: true });
    api.get(`/dishes/${this.dishId}`).then(data => {
      data.cover_image = resolveImage(data.cover_image);
      if (data.ingredients) {
        data.ingredients.forEach(ing => { ing.image = resolveImage(ing.image); });
      }
      if (data.steps) {
        data.steps.forEach(s => { s.image = resolveImage(s.image); });
      }
      this.setData({ dish: data, isFavorited: data.is_favorited, loading: false });
    }).catch(() => {
      this.setData({ loading: false });
    });
  },

  onToggleFavorite() {
    auth.checkLogin().then(() => {
      api.post(`/favorites/${this.dishId}`).then(data => {
        this.setData({ isFavorited: data.is_favorited });
        wx.showToast({ title: data.is_favorited ? '已收藏' : '已取消', icon: 'none' });
      }).catch(err => {
        wx.showToast({ title: err.message, icon: 'none' });
      });
    }).catch(() => {});
  },

  onShareAppMessage() {
    const dish = this.data.dish;
    if (!dish) return { title: '全国特色菜', path: '/pages/index/index' };
    return {
      title: `${dish.name} - 全国特色菜`,
      path: `/pages/detail/detail?id=${this.dishId}`,
      imageUrl: dish.cover_image || ''
    };
  },

  onCoverError() {
    // cover image failed
  },

  onLike() {
    auth.checkLogin().then(() => {
      api.post(`/dishes/${this.dishId}/like`).then(data => {
        this.setData({ 'dish.like_count': data.like_count });
        wx.showToast({ title: '点赞成功', icon: 'none' });
      }).catch(() => {
        wx.showToast({ title: '点赞失败', icon: 'none' });
      });
    }).catch(() => {});
  }
});
