# 大西瓜美食记 - 全国特色菜菜谱

微信小程序 + H5 双端菜谱应用，收录全国 33 个菜系 96 道特色菜品。

## 技术栈

| 端 | 技术 |
|----|------|
| 后端 | Python Flask + SQLAlchemy + MySQL |
| 小程序 | 微信原生开发 (WXML/WXSS/JS) |
| Web H5 | 单页 HTML + Vanilla JS |
| 部署 | Cloudflare Tunnel / serveo 内网穿透 |

## 项目结构

```
├── api/               # API 蓝图 (/api/v1)
│   ├── auth.py        # 登录/注册/微信绑定
│   ├── dishes.py      # 菜品 CRUD
│   ├── cuisines.py    # 菜系、食材库
│   ├── search.py      # 搜索
│   └── user.py        # 收藏/历史
├── models/            # SQLAlchemy 模型
├── services/          # 业务逻辑层
├── admin/             # 管理后台 (/admin)
│   ├── routes.py      # 后台路由
│   └── templates/     # Jinja2 模板
├── miniprogram/       # 微信小程序源码
│   ├── pages/         # 8 个页面
│   ├── components/    # dish-card 组件
│   └── utils/         # api.js / auth.js
├── data/              # 种子数据 & 数据脚本
├── static/uploads/    # 上传文件目录
├── tools/             # cloudflared 等工具
├── app.py             # Flask 开发服务器入口
├── config.py          # 配置文件
└── requirements.txt   # Python 依赖
```

## 快速开始

### 1. 环境准备

```bash
# Python 3.10+
pip install -r requirements.txt

# MySQL 8.0
mysql -u root -p -e "CREATE DATABASE recipe_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

### 2. 配置文件

```bash
cp .env.example .env
# 编辑 .env 填入实际配置
```

### 3. 初始化数据库

```bash
python data/seed_data.py
```

### 4. 启动服务

```bash
# 开发环境
python app.py                    # HTTPS :5000（小程序）
python http_server.py            # HTTP  :5001（公网隧道）

# 一键启动（含公网隧道）
python start_all.py
# 或双击 Windows 批处理: 启动服务.bat
```

### 5. 访问

| 入口 | 地址 |
|------|------|
| 管理后台 | `https://localhost:5000/admin/` (admin/admin123) |
| Web H5 | `http://localhost:5001/` |
| 公网 | 查看 `tools/tunnel_url.txt` |

### 6. 微信小程序

用微信开发者工具导入 `miniprogram/` 目录，修改 `app.js` 中 `baseUrl` 为服务器地址。

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | MySQL 连接串 | `mysql+pymysql://root:123456@localhost:3306/recipe_app` |
| `SECRET_KEY` | Flask 密钥 | 随机值 |
| `JWT_SECRET` | JWT 签名密钥 | 随机值 |
| `WECHAT_APPID` | 微信小程序 AppID | your-appid |
| `WECHAT_SECRET` | 微信小程序 Secret | your-secret |

## API 文档

所有接口前缀 `/api/v1`，返回格式:

```json
{"code": 200, "data": {...}, "msg": "success"}
```

### 公开接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/dishes` | 菜品列表（分页、按菜系筛选） |
| GET | `/dishes/hot` | 热门菜品 |
| GET | `/dishes/recommend` | 推荐菜品 |
| GET | `/dishes/:id` | 菜品详情 |
| GET | `/cuisines` | 菜系列表 |
| GET | `/search` | 搜索（关键词+食材） |
| GET | `/search/hot-tags` | 热门搜索词 |
| POST | `/auth/register` | 账号注册 |
| POST | `/auth/login-password` | 密码登录 |
| POST | `/auth/login` | 微信登录 |

### 需鉴权接口 (Header: `Authorization: Bearer <token>`)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/favorites` | 收藏列表 |
| POST | `/favorites/:dish_id` | 收藏/取消 |
| GET | `/history` | 浏览历史 |
| POST | `/dishes/:id/like` | 点赞 |
| PUT | `/user/profile` | 修改资料 |
| POST | `/upload/avatar` | 上传头像 |
| POST | `/auth/bind-wechat` | 绑定微信 |

## License

MIT
