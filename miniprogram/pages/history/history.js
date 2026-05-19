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
    api.get('/history', { page: 1, page_size: 50 }).then(data => {
      this.setData({ list: data.list, loading: false });
    }).catch(() => {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.detail.id}` });
  },

  onClearAll() {
    wx.showModal({
      title: '清空记录',
      content: '确定要清空所有浏览记录吗？',
      success: (res) => {
        if (res.confirm) {
          api.delete('/history').then(() => {
            this.setData({ list: [] });
            wx.showToast({ title: '已清空', icon: 'success' });
          }).catch(() => {
            wx.showToast({ title: '操作失败', icon: 'none' });
          });
        }
      }
    });
  }
});
