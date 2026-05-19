const api = require('../../utils/api');
const { resolveImage } = api;

Page({
  data: {
    cuisines: [],
    activeCuisine: 0,
    dishes: [],
    page: 1,
    totalPages: 1,
    loading: false,
    noMore: false,
    sortMode: null,
    filterLabel: ''
  },

  onShow() {
    // 每次切换到分类页时刷新菜品数据
    if (this.data.cuisines.length > 0) {
      this.setData({ page: 1, dishes: [], noMore: false });
      this.loadDishes();
    }
  },

  onLoad(options) {
    const app = getApp();
    let categoryFilter = null;
    if (app && app.globalData) {
      categoryFilter = app.globalData.categoryFilter;
      app.globalData.categoryFilter = null;
      const selVal = app.globalData.selectedCuisine;
      if (selVal !== undefined && selVal !== null) {
        this._pendingCuisine = selVal;
        app.globalData.selectedCuisine = null;
      }
    }

    const labels = { all: '八大菜系', snack: '地方小吃', trending: '网红特色菜' };
    let sortMode = null;
    if (categoryFilter === 'snack') sortMode = 'popular';
    if (categoryFilter === 'trending') sortMode = 'featured';

    this.setData({
      sortMode: sortMode,
      filterLabel: labels[categoryFilter] || ''
    });

    api.get('/cuisines').then(data => {
      this.setData({ cuisines: data });
      if (this._pendingCuisine) {
        const idx = data.findIndex(c => c.id == this._pendingCuisine);
        if (idx >= 0) this.setData({ activeCuisine: idx });
        this._pendingCuisine = null;
      }
      this.loadDishes();
    }).catch(() => {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onReachBottom() {
    if (this.data.noMore || this.data.loading) return;
    this.setData({ page: this.data.page + 1 }, () => { this.loadDishes(); });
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

    if (this.data.sortMode) params.sort = this.data.sortMode;

    return api.get('/dishes', params).then(data => {
      (data.list || []).forEach(d => { d.cover_image = resolveImage(d.cover_image); });
      this.setData({
        dishes: this.data.page === 1 ? (data.list || []) : [...this.data.dishes, ...(data.list || [])],
        totalPages: data.total_pages,
        loading: false,
        noMore: this.data.page >= data.total_pages
      });
    }).catch(() => {
      this.setData({ loading: false, page: Math.max(1, this.data.page - 1) });
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onDishTap(e) {
    const id = e.currentTarget.dataset.id;
    if (id) wx.navigateTo({ url: `/pages/detail/detail?id=${id}` });
  }
});
