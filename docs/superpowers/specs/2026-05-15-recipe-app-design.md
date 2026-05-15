# 全国特色菜菜谱微信小程序 — 设计规格文档

**日期：** 2026-05-15
**状态：** 已确认

---

## 一、项目概述

一款主打"全国各地特色菜、地方名菜"的微信小程序，面向做饭新手和想学习各地特色菜的人群。后端 Python Flask + MySQL，含网页管理后台。

## 二、技术选型

| 层 | 技术 | 说明 |
|----|------|------|
| 小程序前端 | 微信小程序原生 | 无需额外框架 |
| 后端 | Python Flask | 轻量，Jinja2模板渲染管理后台 |
| ORM | SQLAlchemy | 数据库操作 |
| 数据库 | MySQL | 主存储 |
| 图片存储 | 本地 static/uploads/ | 预留云存储接口 |
| 管理后台 | Flask Jinja2 内嵌 | 同一应用，/admin/路由 |

## 三、数据库设计（8 张表）

```sql
-- cuisines 菜系分类表
id, name, province, description, icon, sort_order, created_at

-- dishes 菜谱主表
id, name, cuisine_id(FK), province, cover_image, cooking_time,
difficulty(简单/中等/困难), taste, description, tips,
view_count, like_count, fav_count, status(上架/下架), created_at, updated_at

-- ingredients 食材表
id, dish_id(FK), name, amount, type(主料/辅料/调料), sort_order

-- steps 烹饪步骤表
id, dish_id(FK), step_number, content, image

-- users 微信用户表
id, openid(唯一), nickname, avatar, created_at, last_login

-- favorites 收藏表
id, user_id(FK), dish_id(FK), created_at

-- browse_history 浏览历史表
id, user_id(FK), dish_id(FK), created_at

-- admin_users 管理员表
id, username, password_hash, created_at
```

## 四、小程序页面结构（4 Tab）

```
├── Tab 1: 首页 (index)
│   ├── 搜索栏（顶部）
│   ├── 热门菜品轮播
│   ├── 菜系分类标签（八大菜系 + 地方菜系，横向滚动）
│   ├── 今日推荐（卡片列表）
│   └── 快捷入口（八大菜系/地方小吃/网红特色菜）
│
├── Tab 2: 分类 (category)
│   ├── 顶部横向滚动菜系Tab
│   └── 菜品卡片列表（左图右文：菜名、菜系、时长、难度）
│
├── Tab 3: 搜索 (search)
│   ├── 搜索输入框
│   ├── 热门搜索标签
│   └── 搜索结果列表
│
├── Tab 4: 个人中心 (profile)
│   ├── 微信授权登录
│   ├── 我的收藏
│   └── 浏览历史
│
└── 详情页 (detail，非Tab)
    ├── 顶部：菜品封面图 + 菜名 + 菜系标签
    ├── 基础信息：时长、难度、口味
    ├── 食材清单：主料/辅料/调料分区
    ├── 分步教程：编号步骤列表
    ├── 小贴士卡片
    └── 底部操作栏：收藏、点赞、分享
```

## 五、UI 设计规范

- **配色方案：暖橙美食风**
  - 主色：`#FF6B35`（暖橙）
  - 辅助色：`#FF8C5A`（浅橙）
  - 背景色：`#FFF0E6` / `#FFF5F0`
  - 文字色：`#333333`（正文）/ `#999999`（次要）
  - 白色卡片承载内容模块
- **首页布局：卡片分区式** — 每个功能模块用独立卡片，视觉层次分明
- **详情页：分区平铺式** — 所有内容纵向排列，边看边做菜
- **分类页：顶部Tab + 卡片列表** — 左图右文，信息完整

## 六、API 接口设计

### 小程序端 `/api/v1/`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /cuisines | 菜系列表 |
| GET | /cuisines/:id | 菜系详情 |
| GET | /dishes | 菜谱列表（分页+筛选） |
| GET | /dishes/:id | 菜谱详情（含食材+步骤） |
| GET | /dishes/recommend | 今日推荐（随机） |
| GET | /dishes/hot | 热门菜谱 |
| GET | /search | 搜索（q=关键词, type=类型） |
| GET | /search/hot-tags | 热门搜索标签 |
| POST | /auth/login | 微信登录（code换token） |
| GET | /user/profile | 用户信息 |
| POST | /favorites/:dish_id | 收藏/取消收藏（toggle） |
| GET | /favorites | 我的收藏 |
| POST | /history/:dish_id | 记录浏览 |
| GET | /history | 浏览历史 |

### 管理后台 `/admin/`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | /admin/login | 管理员登录 |
| GET | /admin/dashboard | 数据统计面板 |
| GET/POST | /admin/cuisines | 菜系管理 |
| DELETE | /admin/cuisines/:id | 删除菜系 |
| GET/POST | /admin/dishes | 菜谱管理（含图片上传） |
| DELETE | /admin/dishes/:id | 删除菜谱 |
| POST | /admin/dishes/:id/toggle | 上架/下架 |

**通用约定：**
- 分页：`?page=1&page_size=20`
- 鉴权：小程序 `Authorization: Bearer <token>`，管理后台 Session
- 收藏 toggle：同一接口，已收藏则取消，未收藏则添加

## 七、微信登录流程

1. 小程序调用 `wx.login()` 获取 code
2. 前端将 code 发送到 `POST /api/v1/auth/login`
3. 后端用 code 向微信接口换取 openid 和 session_key
4. 后端查找或创建用户记录，生成 JWT token 返回
5. 前端存储 token，后续请求带 Authorization header
6. 用户拒绝授权时，前端提示无法使用收藏/历史功能

## 八、项目目录结构

```
project/
├── app.py                     # Flask 入口
├── config.py                  # 配置
├── models/
│   ├── __init__.py            # SQLAlchemy 初始化
│   ├── cuisine.py
│   ├── dish.py
│   ├── ingredient.py
│   ├── step.py
│   ├── user.py
│   ├── favorite.py
│   └── browse_history.py
├── api/
│   ├── __init__.py            # Blueprint 注册
│   ├── cuisines.py
│   ├── dishes.py
│   ├── search.py
│   ├── auth.py
│   └── user.py
├── admin/
│   ├── __init__.py            # Admin Blueprint
│   ├── routes.py
│   └── templates/
│       ├── base.html
│       ├── login.html
│       ├── dashboard.html
│       ├── cuisines.html
│       └── dishes.html
├── services/
│   ├── dish_service.py
│   └── user_service.py
├── static/
│   └── uploads/               # 图片存储
├── data/
│   └── seed_data.py           # 初始数据导入
├── miniprogram/               # 小程序源码
│   ├── app.js / app.json / app.wxss
│   ├── pages/
│   │   ├── index/             # 首页
│   │   ├── category/          # 分类
│   │   ├── search/            # 搜索
│   │   ├── detail/            # 详情
│   │   └── profile/           # 个人中心
│   ├── components/
│   │   ├── dish-card/         # 菜品卡片组件
│   │   ├── cuisine-tag/       # 菜系标签组件
│   │   └── recipe-step/       # 步骤组件
│   └── utils/
│       ├── api.js             # 接口请求封装
│       └── auth.js            # 登录工具
└── requirements.txt
```

## 九、开发顺序

1. 数据库模型 + 种子数据
2. Flask API 接口
3. 管理后台页面
4. 微信小程序前端
5. 微信登录对接
