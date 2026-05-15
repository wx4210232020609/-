const app = getApp();
const auth = require('../../utils/auth');
const api = require('../../utils/api');

Page({
  data: {
    isLogin: false,
    userInfo: null,
    favoritesCount: 0,
    historyCount: 0
  },

  onShow() {
    this.setData({
      isLogin: app.globalData.isLogin,
      userInfo: app.globalData.userInfo
    });
    if (app.globalData.isLogin) {
      this.loadCounts();
    }
  },

  loadCounts() {
    Promise.all([
      api.get('/favorites', { page_size: 1 }).then(d => this.setData({ favoritesCount: d.total })),
      api.get('/history', { page_size: 1 }).then(d => this.setData({ historyCount: d.total }))
    ]).catch(() => {});
  },

  onLogin() {
    auth.login().then(user => {
      this.setData({ isLogin: true, userInfo: user });
      wx.showToast({ title: '登录成功', icon: 'success' });
      this.loadCounts();
    }).catch(err => {
      wx.showToast({ title: '登录失败，请重试', icon: 'none' });
    });
  },

  onLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定要退出登录吗？',
      success(res) {
        if (res.confirm) {
          auth.logout();
          this.setData({ isLogin: false, userInfo: null, favoritesCount: 0, historyCount: 0 });
        }
      }.bind(this)
    });
  },

  onNavFavorites() {
    if (!app.globalData.isLogin) {
      wx.showToast({ title: '请先登录', icon: 'none' });
      return;
    }
    wx.showToast({ title: '功能开发中', icon: 'none' });
  },

  onNavHistory() {
    if (!app.globalData.isLogin) {
      wx.showToast({ title: '请先登录', icon: 'none' });
      return;
    }
    wx.showToast({ title: '功能开发中', icon: 'none' });
  }
});
