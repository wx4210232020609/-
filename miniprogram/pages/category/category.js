const api = require('../../utils/api');

Page({
  data: {
    cuisines: [],
    activeCuisine: 0,
    dishes: [],
    page: 1,
    totalPages: 1,
    loading: false,
    noMore: false
  },

  onLoad(options) {
    api.get('/cuisines').then(data => {
      this.setData({ cuisines: data });
      if (options.cuisine_id) {
        const idx = data.findIndex(c => c.id == options.cuisine_id);
        if (idx >= 0) this.setData({ activeCuisine: idx });
      }
      this.loadDishes();
    });
  },

  onPullDownRefresh() {
    this.setData({ page: 1, dishes: [], noMore: false });
    this.loadDishes().then(() => wx.stopPullDownRefresh());
  },

  onReachBottom() {
    if (this.data.page < this.data.totalPages && !this.data.loading) {
      this.setData({ page: this.data.page + 1 });
      this.loadDishes();
    }
  },

  onCuisineTap(e) {
    const idx = e.currentTarget.dataset.index;
    this.setData({ activeCuisine: idx, page: 1, dishes: [], noMore: false });
    this.loadDishes();
  },

  loadDishes() {
    this.setData({ loading: true });
    const cuisine = this.data.cuisines[this.data.activeCuisine];
    const params = { page: this.data.page, page_size: 10 };
    if (cuisine) params.cuisine_id = cuisine.id;

    return api.get('/dishes', params).then(data => {
      this.setData({
        dishes: this.data.page === 1 ? data.list : [...this.data.dishes, ...data.list],
        totalPages: data.total_pages,
        loading: false,
        noMore: this.data.page >= data.total_pages
      });
    }).catch(() => {
      this.setData({ loading: false });
    });
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.currentTarget.dataset.id}` });
  }
});
