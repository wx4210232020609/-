const getAppSafe = () => {
  try { return getApp(); } catch (e) { return null; }
};

const getStaticBase = () => {
  const app = getAppSafe();
  if (app && app.globalData && app.globalData.staticBase) {
    return app.globalData.staticBase;
  }
  if (app && app.globalData && app.globalData.baseUrl) {
    return app.globalData.baseUrl.replace(/\/api\/v1$/, '');
  }
  return 'http://127.0.0.1:5000';
};

const resolveImage = (path) => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  if (path.startsWith('/')) {
    return getStaticBase() + path;
  }
  return path;
};

const request = (url, method = 'GET', data = {}) => {
  return new Promise((resolve, reject) => {
    const app = getAppSafe();
    const baseUrl = (app && app.globalData && app.globalData.baseUrl) || 'http://localhost:5000/api/v1';
    const token = (app && app.globalData && app.globalData.token) || '';

    wx.request({
      url: baseUrl + url,
      method,
      data,
      header: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': 'Bearer ' + token } : {})
      },
      success(res) {
        // 自动刷新 token
        const newToken = res.header['X-New-Token'] || res.header['x-new-token'];
        if (newToken) {
          wx.setStorageSync('token', newToken);
          if (app && app.globalData) app.globalData.token = newToken;
        }

        if (res.statusCode === 200 && res.data.code === 200) {
          resolve(res.data.data);
        } else if (res.statusCode === 401) {
          wx.removeStorageSync('token');
          if (app && app.globalData) app.globalData.isLogin = false;
          reject(new Error(res.data.msg || '请先登录'));
        } else {
          reject(new Error(res.data.msg || '请求失败'));
        }
      },
      fail(err) {
        reject(new Error(err.errMsg || '网络请求失败'));
      }
    });
  });
};

module.exports = {
  get: (url, data) => request(url, 'GET', data),
  post: (url, data) => request(url, 'POST', data),
  put: (url, data) => request(url, 'PUT', data),
  delete: (url, data) => request(url, 'DELETE', data),
  resolveImage
};
