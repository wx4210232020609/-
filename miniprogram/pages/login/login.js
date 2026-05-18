const api = require('../../utils/api');

Page({
  data: {
    activeTab: 'login',
    // 登录表单
    username: '',
    password: '',
    // 注册表单
    regUsername: '',
    regPassword: '',
    regConfirm: '',
    loading: false
  },

  onSwitchTab(e) {
    const tab = e.currentTarget.dataset.tab;
    this.setData({ activeTab: tab });
  },

  onUsernameInput(e) {
    this.setData({ username: e.detail.value });
  },

  onPasswordInput(e) {
    this.setData({ password: e.detail.value });
  },

  onRegUsernameInput(e) {
    this.setData({ regUsername: e.detail.value });
  },

  onRegPasswordInput(e) {
    this.setData({ regPassword: e.detail.value });
  },

  onRegConfirmInput(e) {
    this.setData({ regConfirm: e.detail.value });
  },

  doLogin() {
    const username = this.data.username.trim();
    const password = this.data.password;

    if (!username || !password) {
      wx.showToast({ title: '请填写账号和密码', icon: 'none' });
      return;
    }

    this.setData({ loading: true });
    api.post('/auth/login-password', { username, password }).then(data => {
      this._onLoginSuccess(data);
    }).catch(err => {
      wx.showToast({ title: err.message || '登录失败', icon: 'none' });
    }).finally(() => {
      this.setData({ loading: false });
    });
  },

  doRegister() {
    const username = this.data.regUsername.trim();
    const password = this.data.regPassword;
    const confirm = this.data.regConfirm;

    if (!username || !password) {
      wx.showToast({ title: '请填写账号和密码', icon: 'none' });
      return;
    }
    if (username.length < 2) {
      wx.showToast({ title: '账号至少2个字符', icon: 'none' });
      return;
    }
    if (password.length < 6) {
      wx.showToast({ title: '密码至少6位', icon: 'none' });
      return;
    }
    if (password !== confirm) {
      wx.showToast({ title: '两次密码不一致', icon: 'none' });
      return;
    }

    this.setData({ loading: true });
    api.post('/auth/register', { username, password }).then(data => {
      this._onLoginSuccess(data);
      wx.showToast({ title: '注册成功', icon: 'success' });
    }).catch(err => {
      wx.showToast({ title: err.message || '注册失败', icon: 'none' });
    }).finally(() => {
      this.setData({ loading: false });
    });
  },

  _onLoginSuccess(data) {
    wx.setStorageSync('token', data.token);
    wx.setStorageSync('userInfo', data.user);
    const app = getApp();
    if (app && app.globalData) {
      app.globalData.token = data.token;
      app.globalData.isLogin = true;
      app.globalData.userInfo = data.user;
    }
    const pages = getCurrentPages();
    if (pages.length > 1) {
      wx.navigateBack();
    } else {
      wx.switchTab({ url: '/pages/profile/profile' });
    }
  }
});
