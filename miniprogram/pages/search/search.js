const api = require('../../utils/api');

Page({
  data: {
    keyword: '',
    hotTags: [],
    results: [],
    searched: false,
    page: 1,
    loading: false,
    noMore: false
  },

  onLoad() {
    api.get('/search/hot-tags').then(data => this.setData({ hotTags: data }))
      .catch(() => { wx.showToast({ title: '加载失败', icon: 'none' }); });
  },

  onInput(e) {
    this.setData({ keyword: e.detail.value });
  },

  onSearch() {
    const q = this.data.keyword.trim();
    if (!q) return;
    this.setData({ page: 1, results: [], searched: true, noMore: false });
    this.doSearch();
  },

  onTagTap(e) {
    const tag = e.currentTarget.dataset.tag;
    this.setData({ keyword: tag.name, page: 1, results: [], searched: true, noMore: false });
    this.doSearch();
  },

  onReachBottom() {
    if (this.data.noMore || this.data.loading) return;
    this.setData({ page: this.data.page + 1 }, () => { this.doSearch(); });
  },

  doSearch() {
    this.setData({ loading: true });
    api.get('/search', { q: this.data.keyword.trim(), page: this.data.page, page_size: 10 })
      .then(data => {
        const list = data.list || [];
        const results = this.data.page === 1 ? list : [...this.data.results, ...list];
        this.setData({
          results: results,
          loading: false,
          noMore: this.data.page >= (data.total_pages || 1)
        });
      }).catch(() => {
        this.setData({ loading: false, page: Math.max(1, this.data.page - 1) });
        wx.showToast({ title: '加载失败', icon: 'none' });
      });
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.detail.id}` });
  }
});
