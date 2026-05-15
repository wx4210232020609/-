const api = require('../../utils/api');

Page({
  data: {
    keyword: '',
    hotTags: [],
    results: [],
    searched: false,
    page: 1,
    loading: false
  },

  onLoad() {
    api.get('/search/hot-tags').then(data => this.setData({ hotTags: data }));
  },

  onInput(e) {
    this.setData({ keyword: e.detail.value });
  },

  onSearch() {
    const q = this.data.keyword.trim();
    if (!q) return;
    this.setData({ page: 1, results: [], searched: true });
    this.doSearch();
  },

  onTagTap(e) {
    const tag = e.currentTarget.dataset.tag;
    this.setData({ keyword: tag.name, page: 1, results: [], searched: true });
    this.doSearch();
  },

  onReachBottom() {
    const totalPages = Math.ceil(this.data.results.length / 10) + 1;
    if (!this.data.loading) {
      this.setData({ page: this.data.page + 1 });
      this.doSearch();
    }
  },

  doSearch() {
    this.setData({ loading: true });
    api.get('/search', { q: this.data.keyword.trim(), page: this.data.page, page_size: 10 })
      .then(data => {
        this.setData({
          results: this.data.page === 1 ? data.list : [...this.data.results, ...data.list],
          loading: false
        });
      }).catch(() => this.setData({ loading: false }));
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.currentTarget.dataset.id}` });
  }
});
