const api = require('../../utils/api');
const { resolveImage } = api;

Page({
  data: {
    banners: [],
    cuisines: [],
    recommends: []
  },

  onLoad() {
    this.loadData();
  },

  onShow() {
    // 每次切换到首页时刷新推荐数据
    if (this.data.cuisines.length > 0) {
      api.get('/dishes/recommend').then(data => this.setData({ recommends: data })).catch(() => {});
    }
  },

  onPullDownRefresh() {
    this.loadData().finally(() => wx.stopPullDownRefresh());
  },

  loadData() {
    return Promise.all([
      api.get('/dishes/hot').then(data => {
        const list = Array.isArray(data) ? data : (data.list || []);
        this.setData({ banners: list.slice(0, 5).map(d => { d.cover_image = resolveImage(d.cover_image); return d; }) });
      }),
      api.get('/cuisines').then(data => this.setData({ cuisines: data })),
      api.get('/dishes/recommend').then(data => {
        const list = data.list || data;
        (Array.isArray(list) ? list : []).forEach(d => { d.cover_image = resolveImage(d.cover_image); });
        this.setData({ recommends: list });
      }),
    ]).catch(() => {});
  },

  onSearchTap() {
    wx.switchTab({ url: '/pages/search/search' });
  },

  onCuisineTap(e) {
    const app = getApp();
    if (app && app.globalData) {
      app.globalData.selectedCuisine = e.currentTarget.dataset.id;
    }
    wx.switchTab({ url: '/pages/category/category' });
  },

  onDishTap(e) {
    const id = e.detail.id || e.currentTarget.dataset.id;
    if (id) wx.navigateTo({ url: `/pages/detail/detail?id=${id}` });
  },

  onImageError() {
    // Image failed to load - the gray background is sufficient
  },

  onQuickEntry(e) {
    const app = getApp();
    const type = e.currentTarget.dataset.type;
    if (app && app.globalData) {
      app.globalData.categoryFilter = type;
    }
    wx.switchTab({ url: '/pages/category/category' });
  }
});
