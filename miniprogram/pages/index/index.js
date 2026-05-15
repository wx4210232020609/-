const api = require('../../utils/api');

Page({
  data: {
    banners: [],
    cuisines: [],
    recommends: [],
    hotTags: []
  },

  onLoad() {
    this.loadData();
  },

  onPullDownRefresh() {
    this.loadData().then(() => wx.stopPullDownRefresh());
  },

  loadData() {
    return Promise.all([
      api.get('/dishes/hot').then(data => this.setData({ banners: data.slice(0, 5) })),
      api.get('/cuisines').then(data => this.setData({ cuisines: data })),
      api.get('/dishes/recommend').then(data => this.setData({ recommends: data })),
    ]).catch(() => {});
  },

  onSearchTap() {
    wx.switchTab({ url: '/pages/search/search' });
  },

  onCuisineTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.switchTab({ url: `/pages/category/category?cuisine_id=${id}` });
  },

  onDishTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: `/pages/detail/detail?id=${id}` });
  },

  onQuickEntry(e) {
    const type = e.currentTarget.dataset.type;
    wx.switchTab({ url: `/pages/category/category?type=${type}` });
  }
});
