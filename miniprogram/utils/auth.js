const getAppSafe = () => {
  try { return getApp(); } catch (e) { return null; }
};
const api = require('./api');

const isLoggedIn = () => {
  const app = getAppSafe();
  return !!(app && app.globalData && app.globalData.isLogin && app.globalData.token);
};

const checkLogin = () => {
  return new Promise((resolve, reject) => {
    if (isLoggedIn()) {
      resolve();
    } else {
      wx.showModal({
        title: '请先登录',
        content: '该功能需要登录后才能使用',
        confirmText: '去登录',
        cancelText: '取消',
        success(res) {
          if (res.confirm) {
            // 跳转到登录页面
            wx.navigateTo({ url: '/pages/login/login' });
          }
          reject(new Error('未登录'));
        }
      });
    }
  });
};

const login = () => {
  return new Promise((resolve, reject) => {
    wx.login({
      success(res) {
        if (res.code) {
          api.post('/auth/login', { code: res.code })
            .then(data => {
              wx.setStorageSync('token', data.token);
              wx.setStorageSync('userInfo', data.user);
              const app = getAppSafe();
              if (app && app.globalData) {
                app.globalData.token = data.token;
                app.globalData.isLogin = true;
                app.globalData.userInfo = data.user;
              }
              resolve(data.user);
            })
            .catch(err => reject(err));
        } else {
          reject(new Error('获取登录凭证失败'));
        }
      },
      fail(err) {
        reject(new Error('微信登录接口调用失败'));
      }
    });
  });
};

const logout = () => {
  wx.removeStorageSync('token');
  wx.removeStorageSync('userInfo');
  const app = getAppSafe();
  if (app && app.globalData) {
    app.globalData.token = '';
    app.globalData.isLogin = false;
    app.globalData.userInfo = null;
  }
};

const updateProfile = (updates) => {
  return api.put('/user/profile', updates).then(data => {
    wx.setStorageSync('userInfo', data);
    const app = getAppSafe();
    if (app && app.globalData) {
      app.globalData.userInfo = data;
    }
    return data;
  });
};

module.exports = { isLoggedIn, checkLogin, login, logout, updateProfile };
