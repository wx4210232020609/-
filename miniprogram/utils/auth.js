const app = getApp();
const api = require('./api');

const login = () => {
  return new Promise((resolve, reject) => {
    wx.login({
      success(res) {
        if (res.code) {
          api.post('/auth/login', { code: res.code })
            .then(data => {
              wx.setStorageSync('token', data.token);
              wx.setStorageSync('userInfo', data.user);
              app.globalData.token = data.token;
              app.globalData.isLogin = true;
              app.globalData.userInfo = data.user;
              resolve(data.user);
            })
            .catch(err => {
              reject(err);
            });
        } else {
          reject(new Error('wx.login 失败'));
        }
      },
      fail(err) {
        reject(err);
      }
    });
  });
};

const logout = () => {
  wx.removeStorageSync('token');
  wx.removeStorageSync('userInfo');
  app.globalData.token = '';
  app.globalData.isLogin = false;
  app.globalData.userInfo = null;
};

module.exports = { login, logout };
