const auth = require('../../utils/auth');
const api = require('../../utils/api');
const { resolveImage } = api;

Page({
  data: {
    isLogin: false,
    userInfo: null,
    favoritesCount: 0,
    historyCount: 0,
    wechatLoading: false,

    showNickModal: false,
    editNickname: '',
    showPwdModal: false,
    oldPassword: '',
    newPassword: '',
    saving: false
  },

  onShow() {
    this.syncLoginState();
    if (this.data.isLogin) {
      this.loadCounts();
    }
  },

  syncLoginState() {
    const app = getApp();
    let isLogin = !!(app && app.globalData && app.globalData.isLogin);
    let userInfo = (app && app.globalData && app.globalData.userInfo) || null;

    // 兜底：如果 globalData 没有登录态但 storage 有 token，从 storage 恢复
    if (!isLogin || !userInfo) {
      const token = wx.getStorageSync('token');
      if (token) {
        isLogin = true;
        userInfo = wx.getStorageSync('userInfo') || null;
        if (app && app.globalData) {
          app.globalData.token = token;
          app.globalData.isLogin = true;
          app.globalData.userInfo = userInfo;
        }
      }
    }

    if (userInfo && userInfo.avatar) {
      userInfo = Object.assign({}, userInfo);
      userInfo.avatar = resolveImage(userInfo.avatar);
    }
    this.setData({ isLogin, userInfo });
  },

  loadCounts() {
    Promise.all([
      api.get('/favorites', { page_size: 1 }).then(d => this.setData({ favoritesCount: d.total || 0 })),
      api.get('/history', { page_size: 1 }).then(d => this.setData({ historyCount: d.total || 0 }))
    ]).catch(() => {});
  },

  // ========== 微信登录 ==========

  onLogin() {
    if (this.data.wechatLoading) return;
    this.setData({ wechatLoading: true });
    auth.login().then(user => {
      if (user.avatar) user.avatar = resolveImage(user.avatar);
      this.setData({ isLogin: true, userInfo: user });
      wx.showToast({ title: '登录成功', icon: 'success' });
      this.loadCounts();
    }).catch(err => {
      wx.showToast({ title: err.message || '登录失败', icon: 'none' });
    }).finally(() => {
      this.setData({ wechatLoading: false });
    });
  },

  // ========== 账号登录 ==========

  onNavLogin() {
    wx.navigateTo({ url: '/pages/login/login' });
  },

  // ========== 绑定微信 ==========

  onBindWechat() {
    wx.login({
      success: (res) => {
        if (res.code) {
          api.post('/auth/bind-wechat', { code: res.code }).then(data => {
            if (data.user.avatar) data.user.avatar = resolveImage(data.user.avatar);
            wx.setStorageSync('userInfo', data.user);
            const app = getApp();
            if (app && app.globalData) {
              app.globalData.userInfo = data.user;
            }
            this.setData({ userInfo: data.user });
            wx.showToast({ title: '微信绑定成功', icon: 'success' });
          }).catch(err => {
            wx.showToast({ title: err.message || '绑定失败', icon: 'none' });
          });
        }
      }
    });
  },

  // ========== 退出 ==========

  onLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          auth.logout();
          this.setData({ isLogin: false, userInfo: null, favoritesCount: 0, historyCount: 0 });
        }
      }
    });
  },

  // ========== 编辑资料 ==========

  onEditNickname() {
    this.setData({
      showNickModal: true,
      editNickname: this.data.userInfo ? this.data.userInfo.nickname : ''
    });
  },

  onNickInput(e) {
    this.setData({ editNickname: e.detail.value });
  },

  onCloseNickModal() {
    this.setData({ showNickModal: false });
  },

  onSaveNickname() {
    const name = this.data.editNickname.trim();
    if (!name) {
      wx.showToast({ title: '昵称不能为空', icon: 'none' });
      return;
    }
    this.setData({ saving: true });
    auth.updateProfile({ nickname: name }).then(user => {
      if (user.avatar) user.avatar = resolveImage(user.avatar);
      this.setData({ userInfo: user });
      wx.showToast({ title: '昵称已更新', icon: 'success' });
      this.onCloseNickModal();
    }).catch(() => {
      wx.showToast({ title: '保存失败', icon: 'none' });
    }).finally(() => {
      this.setData({ saving: false });
    });
  },

  onEditAvatar() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sizeType: ['compressed'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        const tempFilePath = res.tempFiles[0].tempFilePath;
        this._uploadAvatar(tempFilePath);
      }
    });
  },

  _uploadAvatar(filePath) {
    wx.showLoading({ title: '上传中...' });
    const app = getApp();
    const baseUrl = (app && app.globalData && app.globalData.baseUrl) || '';
    const token = (app && app.globalData && app.globalData.token) || '';
    const staticBase = (app && app.globalData && app.globalData.staticBase) || '';
    const uploadUrl = baseUrl.replace(/\/api\/v1$/, '') + '/api/v1/upload/avatar';

    wx.uploadFile({
      url: uploadUrl,
      filePath: filePath,
      name: 'file',
      header: { 'Authorization': 'Bearer ' + token },
      success: (uploadRes) => {
        wx.hideLoading();
        try {
          const data = JSON.parse(uploadRes.data);
          if (data.code === 200) {
            // 上传成功，后端已自动保存 avatar 到用户记录
            // 直接更新本地状态，拼接完整 URL 用于显示
            const avatarPath = data.data.avatar;
            const fullAvatar = avatarPath.startsWith('http') ? avatarPath : staticBase + avatarPath;

            // 更新本地 userInfo（避免直接 mutation）
            const userInfo = { ...this.data.userInfo, avatar: fullAvatar };
            wx.setStorageSync('userInfo', userInfo);
            if (app && app.globalData) {
              app.globalData.userInfo = userInfo;
            }
            this.setData({ userInfo });
            wx.showToast({ title: '头像已更新', icon: 'success' });
          } else {
            wx.showToast({ title: data.msg || '上传失败', icon: 'none' });
          }
        } catch (e) {
          wx.showToast({ title: '上传失败', icon: 'none' });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: '上传失败', icon: 'none' });
      }
    });
  },

  // ========== 导航 ==========

  onNavFavorites() {
    auth.checkLogin().then(() => {
      wx.navigateTo({ url: '/pages/favorites/favorites' });
    }).catch(() => {});
  },

  onNavHistory() {
    auth.checkLogin().then(() => {
      wx.navigateTo({ url: '/pages/history/history' });
    }).catch(() => {});
  },

  onChangePassword() {
    this.setData({ showPwdModal: true, oldPassword: '', newPassword: '' });
  },

  onPwdOldInput(e) {
    this.setData({ oldPassword: e.detail.value });
  },

  onPwdNewInput(e) {
    this.setData({ newPassword: e.detail.value });
  },

  onClosePwdModal() {
    this.setData({ showPwdModal: false });
  },

  onSavePassword() {
    const oldPwd = this.data.oldPassword.trim();
    const newPwd = this.data.newPassword.trim();
    if (!oldPwd || !newPwd) {
      wx.showToast({ title: '请填写旧密码和新密码', icon: 'none' });
      return;
    }
    if (newPwd.length < 6) {
      wx.showToast({ title: '新密码至少6位', icon: 'none' });
      return;
    }
    this.setData({ saving: true });
    api.put('/user/password', { old_password: oldPwd, new_password: newPwd }).then(() => {
      wx.showToast({ title: '密码修改成功', icon: 'success' });
      this.onClosePwdModal();
    }).catch(err => {
      wx.showToast({ title: err.message || '修改失败', icon: 'none' });
    }).finally(() => {
      this.setData({ saving: false });
    });
  },

  onAbout() {
    wx.showModal({
      title: '关于我们',
      content: '全国特色菜菜谱小程序，汇集八大菜系及各地特色美食做法，让您轻松学做地道中国菜。',
      showCancel: false,
      confirmText: '知道了'
    });
  },

  noop() {}
});
