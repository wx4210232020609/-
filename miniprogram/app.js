App({
  onLaunch() {
    this.checkLoginStatus();
  },

  checkLoginStatus() {
    const token = wx.getStorageSync('token');
    if (token) {
      this.globalData.isLogin = true;
      this.globalData.token = token;
      const userInfo = wx.getStorageSync('userInfo');
      if (userInfo) {
        this.globalData.userInfo = userInfo;
      }
    }
  },

  globalData: {
    isLogin: false,
    token: '',
    userInfo: null,
    baseUrl: 'https://192.168.0.105:5000/api/v1',
    staticBase: 'https://192.168.0.105:5000'
  }
});
