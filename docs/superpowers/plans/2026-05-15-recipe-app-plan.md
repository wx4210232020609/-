# 全国特色菜菜谱微信小程序 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建全国特色菜菜谱微信小程序全栈项目：Python Flask 后端 + MySQL 数据库 + 管理后台 + 微信小程序前端

**Architecture:** Flask 单应用架构，REST API 为小程序提供数据，Jinja2 模板渲染管理后台，SQLAlchemy ORM 操作 MySQL，JWT 做小程序鉴权，Session 做后台鉴权

**Tech Stack:** Python 3.10+, Flask 3.0, SQLAlchemy 2.0, MySQL 8.0, PyJWT, 微信小程序原生框架

---

## Phase 1: 项目基础 + 数据库模型

### Task 1: 项目脚手架搭建

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `app.py`
- Create: `models/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
Flask==3.0.0
Flask-SQLAlchemy==3.1.1
Flask-CORS==4.0.0
PyMySQL==1.1.0
PyJWT==2.8.0
cryptography==41.0.7
Pillow==10.1.0
python-dotenv==1.0.0
Werkzeug==3.0.1
```

- [ ] **Step 2: 安装依赖**

```bash
pip install -r requirements.txt
```

- [ ] **Step 3: 创建 config.py**

```python
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:123456@localhost:3306/recipe_app?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # 微信小程序配置
    WECHAT_APPID = os.environ.get('WECHAT_APPID', 'your-appid')
    WECHAT_SECRET = os.environ.get('WECHAT_SECRET', 'your-secret')
    # JWT
    JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key')
    JWT_EXPIRATION_HOURS = 72
    # 上传配置
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
```

- [ ] **Step 4: 创建 models/__init__.py**

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_app(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
```

- [ ] **Step 5: 创建 app.py 入口**

```python
from flask import Flask
from flask_cors import CORS
from config import Config
from models import init_app


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)
    init_app(app)
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
```

- [ ] **Step 6: 验证服务器启动**

```bash
python app.py
```
Expected: `* Running on http://127.0.0.1:5000`

---

### Task 2: 数据库模型 - 核心表

**Files:**
- Create: `models/cuisine.py`
- Create: `models/dish.py`
- Create: `models/ingredient.py`
- Create: `models/step.py`

- [ ] **Step 1: 创建 models/cuisine.py**

```python
from datetime import datetime
from models import db


class Cuisine(db.Model):
    __tablename__ = 'cuisines'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False, comment='菜系名称')
    province = db.Column(db.String(50), nullable=False, comment='所属省份')
    description = db.Column(db.String(500), default='', comment='菜系简介')
    icon = db.Column(db.String(200), default='', comment='图标')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    dishes = db.relationship('Dish', backref='cuisine', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'province': self.province,
            'description': self.description,
            'icon': self.icon,
            'sort_order': self.sort_order,
            'dish_count': self.dishes.filter_by(status='上架').count()
        }
```

- [ ] **Step 2: 创建 models/dish.py**

```python
from datetime import datetime
from models import db


class Dish(db.Model):
    __tablename__ = 'dishes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='菜品名称')
    cuisine_id = db.Column(db.Integer, db.ForeignKey('cuisines.id'), nullable=False)
    province = db.Column(db.String(50), default='', comment='所属省份')
    cover_image = db.Column(db.String(500), default='', comment='封面图')
    cooking_time = db.Column(db.Integer, default=30, comment='烹饪时长(分钟)')
    difficulty = db.Column(db.String(10), default='中等', comment='难度:简单/中等/困难')
    taste = db.Column(db.String(50), default='', comment='口味特点')
    description = db.Column(db.Text, default='', comment='菜品简介')
    tips = db.Column(db.Text, default='', comment='烹饪小贴士')
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    fav_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(10), default='上架', comment='上架/下架')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    ingredients = db.relationship('Ingredient', backref='dish', lazy='dynamic',
                                  order_by='Ingredient.sort_order')
    steps = db.relationship('Step', backref='dish', lazy='dynamic',
                            order_by='Step.step_number')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'cuisine_id': self.cuisine_id,
            'cuisine_name': self.cuisine.name if self.cuisine else '',
            'province': self.province,
            'cover_image': self.cover_image,
            'cooking_time': self.cooking_time,
            'difficulty': self.difficulty,
            'taste': self.taste,
            'description': self.description,
            'tips': self.tips,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'fav_count': self.fav_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else ''
        }

    def to_detail_dict(self):
        data = self.to_dict()
        data['ingredients'] = [ing.to_dict() for ing in self.ingredients]
        data['steps'] = [s.to_dict() for s in self.steps]
        return data
```

- [ ] **Step 3: 创建 models/ingredient.py**

```python
from models import db


class Ingredient(db.Model):
    __tablename__ = 'ingredients'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False, comment='食材名称')
    amount = db.Column(db.String(50), default='适量', comment='用量')
    type = db.Column(db.String(10), default='主料', comment='主料/辅料/调料')
    sort_order = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'amount': self.amount,
            'type': self.type
        }
```

- [ ] **Step 4: 创建 models/step.py**

```python
from models import db


class Step(db.Model):
    __tablename__ = 'steps'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    step_number = db.Column(db.Integer, nullable=False, comment='步骤序号')
    content = db.Column(db.Text, nullable=False, comment='步骤内容')
    image = db.Column(db.String(500), default='', comment='步骤图片')

    def to_dict(self):
        return {
            'id': self.id,
            'step_number': self.step_number,
            'content': self.content,
            'image': self.image
        }
```

---

### Task 3: 数据库模型 - 用户相关表

**Files:**
- Create: `models/user.py`
- Create: `models/favorite.py`
- Create: `models/browse_history.py`

- [ ] **Step 1: 创建 models/user.py**

```python
from datetime import datetime
from models import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    openid = db.Column(db.String(100), unique=True, nullable=False, comment='微信openid')
    nickname = db.Column(db.String(100), default='微信用户', comment='微信昵称')
    avatar = db.Column(db.String(500), default='', comment='微信头像')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nickname': self.nickname,
            'avatar': self.avatar,
            'created_at': self.created_at.isoformat() if self.created_at else ''
        }
```

- [ ] **Step 2: 创建 models/favorite.py**

```python
from datetime import datetime
from models import db


class Favorite(db.Model):
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    dish = db.relationship('Dish')

    def to_dict(self):
        return {
            'id': self.id,
            'dish_id': self.dish_id,
            'created_at': self.created_at.isoformat() if self.created_at else '',
            'dish': self.dish.to_dict() if self.dish else None
        }
```

- [ ] **Step 3: 创建 models/browse_history.py**

```python
from datetime import datetime
from models import db


class BrowseHistory(db.Model):
    __tablename__ = 'browse_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dishes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    dish = db.relationship('Dish')

    def to_dict(self):
        return {
            'id': self.id,
            'dish_id': self.dish_id,
            'created_at': self.created_at.isoformat() if self.created_at else '',
            'dish': self.dish.to_dict() if self.dish else None
        }
```

- [ ] **Step 4: 更新 models/__init__.py 添加所有 model import**

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# 确保所有模型被导入（用于 create_all）
from models.cuisine import Cuisine
from models.dish import Dish
from models.ingredient import Ingredient
from models.step import Step
from models.user import User
from models.favorite import Favorite
from models.browse_history import BrowseHistory


def init_app(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
```

- [ ] **Step 5: 创建 models/admin_user.py**

```python
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from models import db


class AdminUser(db.Model):
    __tablename__ = 'admin_users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'created_at': self.created_at.isoformat() if self.created_at else ''
        }
```

- [ ] **Step 6: 更新 models/__init__.py 添加 AdminUser import**

在 import 区域加入:
```python
from models.admin_user import AdminUser
```

---

### Task 4: 数据库初始化 + 种子数据

**Files:**
- Create: `data/seed_data.py`

- [ ] **Step 1: 创建 data/seed_data.py**

```python
"""种子数据脚本 - 首次运行时执行以填充初始数据"""
from app import create_app
from models import db
from models.cuisine import Cuisine
from models.dish import Dish
from models.ingredient import Ingredient
from models.step import Step
from models.admin_user import AdminUser

app = create_app()

CUISINES = [
    {'name': '川菜', 'province': '四川', 'description': '以麻辣著称，讲究色香味形', 'sort_order': 1},
    {'name': '粤菜', 'province': '广东', 'description': '清淡鲜美，注重原味', 'sort_order': 2},
    {'name': '湘菜', 'province': '湖南', 'description': '香辣鲜美，油重色浓', 'sort_order': 3},
    {'name': '鲁菜', 'province': '山东', 'description': '咸鲜为主，讲究火候', 'sort_order': 4},
    {'name': '苏菜', 'province': '江苏', 'description': '清淡雅致，刀工精细', 'sort_order': 5},
    {'name': '浙菜', 'province': '浙江', 'description': '清鲜爽脆，原汁原味', 'sort_order': 6},
    {'name': '闽菜', 'province': '福建', 'description': '鲜香清淡，善用高汤', 'sort_order': 7},
    {'name': '徽菜', 'province': '安徽', 'description': '重油重色，讲究火功', 'sort_order': 8},
    {'name': '东北菜', 'province': '东北', 'description': '分量足口味重，一菜多味', 'sort_order': 9},
    {'name': '云南菜', 'province': '云南', 'description': '酸辣鲜香，食材丰富多样', 'sort_order': 10},
    {'name': '贵州菜', 'province': '贵州', 'description': '酸辣醇厚，善用辣椒', 'sort_order': 11},
    {'name': '新疆菜', 'province': '新疆', 'description': '浓郁香料，大块吃肉', 'sort_order': 12},
    {'name': '湖北菜', 'province': '湖北', 'description': '咸鲜微辣，擅长蒸煨', 'sort_order': 13},
    {'name': '北京菜', 'province': '北京', 'description': '宫廷风味，讲究精致', 'sort_order': 14},
    {'name': '上海菜', 'province': '上海', 'description': '浓油赤酱，咸淡适口', 'sort_order': 15},
]

SAMPLE_DISHES = [
    {
        'cuisine_name': '川菜',
        'dishes': [
            {
                'name': '麻婆豆腐', 'cooking_time': 30, 'difficulty': '中等', 'taste': '麻辣',
                'description': '四川传统名菜，麻辣鲜香，豆腐嫩滑，肉末酥香',
                'tips': '豆腐焯水时加盐可去豆腥味；炒豆瓣酱要用小火炒出红油',
                'ingredients': [
                    ('豆腐', '500g', '主料'), ('猪肉末', '100g', '主料'),
                    ('豆瓣酱', '2勺', '调料'), ('花椒粉', '适量', '调料'),
                    ('蒜末', '10g', '辅料'), ('葱花', '少许', '辅料'),
                    ('生抽', '1勺', '调料'), ('淀粉', '适量', '辅料'),
                ],
                'steps': [
                    '豆腐切成2cm方块，放入加盐的开水中焯2分钟，捞出沥干',
                    '锅中倒油，放入肉末炒至变色，加入豆瓣酱小火炒出红油',
                    '加入蒜末炒香，倒入适量清水烧开',
                    '轻轻放入豆腐块，加生抽，中火煮5分钟入味',
                    '淀粉加水调匀，淋入锅中勾薄芡，撒花椒粉和葱花出锅',
                ]
            },
            {
                'name': '宫保鸡丁', 'cooking_time': 25, 'difficulty': '中等', 'taste': '糊辣荔枝味',
                'description': '驰名中外的川菜名品，鸡肉嫩滑，花生酥脆，酸甜微辣',
                'tips': '鸡肉要提前腌制；花生米要最后放保持酥脆；芡汁要提前调好',
                'ingredients': [
                    ('鸡胸肉', '300g', '主料'), ('花生米', '50g', '辅料'),
                    ('干辣椒', '10个', '调料'), ('花椒', '1小勺', '调料'),
                    ('大葱', '2根', '辅料'), ('姜', '3片', '辅料'),
                    ('蒜', '3瓣', '辅料'), ('醋', '2勺', '调料'),
                    ('生抽', '1勺', '调料'), ('白糖', '1勺', '调料'),
                    ('淀粉', '适量', '辅料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鸡胸肉切丁，加盐、淀粉、料酒腌制15分钟',
                    '花生米小火炒至金黄酥脆，晾凉备用',
                    '调制碗汁：醋、生抽、白糖、淀粉、少许水混合均匀',
                    '锅中放油，小火炸香花椒和干辣椒至棕红色',
                    '加入鸡丁大火翻炒至变色，放入葱姜蒜爆香',
                    '倒入碗汁快速翻炒均匀，最后拌入花生米出锅',
                ]
            },
        ]
    },
    {
        'cuisine_name': '粤菜',
        'dishes': [
            {
                'name': '白切鸡', 'cooking_time': 45, 'difficulty': '中等', 'taste': '清淡鲜美',
                'description': '广东传统名菜，皮滑肉嫩，原汁原味，蘸姜葱酱食用',
                'tips': '鸡要选择三黄鸡；浸鸡水温保持微沸；浸好后过冰水皮更爽滑',
                'ingredients': [
                    ('三黄鸡', '1只(约1500g)', '主料'), ('姜', '1大块', '辅料'),
                    ('葱', '3根', '辅料'), ('花生油', '3勺', '调料'),
                    ('盐', '适量', '调料'), ('沙姜粉', '少许', '调料'),
                ],
                'steps': [
                    '鸡处理干净，锅中烧水，水量要能没过整只鸡',
                    '水开后放入姜片和葱结，提起鸡放入开水中浸泡10秒取出，重复3次',
                    '将鸡完全浸入水中，水保持微沸状态（约90°C），浸煮20分钟',
                    '关火后再焖10分钟，用筷子扎鸡腿最厚处，无血水流出即熟',
                    '取出鸡放入冰水中浸泡5分钟，捞出沥干斩件装盘',
                    '姜葱切末，加盐和热花生油搅匀做成蘸料',
                ]
            },
            {
                'name': '蜜汁叉烧', 'cooking_time': 60, 'difficulty': '中等', 'taste': '甜香',
                'description': '经典广式烧腊，色泽红亮，肉质软嫩多汁，甜而不腻',
                'tips': '梅头肉最佳，肥瘦相间；腌制时间不少于4小时；烤制时勤刷蜜汁',
                'ingredients': [
                    ('猪梅头肉', '500g', '主料'), ('叉烧酱', '3勺', '调料'),
                    ('蜂蜜', '2勺', '调料'), ('生抽', '1勺', '调料'),
                    ('老抽', '半勺', '调料'), ('蒜末', '5瓣', '辅料'),
                    ('料酒', '1勺', '调料'),
                ],
                'steps': [
                    '猪肉切成长条，用叉子在肉上扎孔便于入味',
                    '将叉烧酱、生抽、老抽、蒜末、料酒混合成腌料',
                    '肉放入腌料中按摩均匀，冰箱冷藏腌制4小时以上',
                    '烤箱预热200°C，肉放在烤架上，下层放烤盘接油汁',
                    '烤20分钟后取出刷一层蜂蜜+腌料汁，翻面再烤15分钟',
                    '再刷一次蜜汁，继续烤10分钟至表面焦香，取出切片',
                ]
            },
        ]
    },
    {
        'cuisine_name': '湘菜',
        'dishes': [
            {
                'name': '剁椒鱼头', 'cooking_time': 40, 'difficulty': '中等', 'taste': '鲜辣',
                'description': '湖南招牌菜，鱼头鲜嫩，剁椒香辣，汤汁浓郁',
                'tips': '选用胖头鱼头；剁椒要铺均匀；蒸制时间不宜过长',
                'ingredients': [
                    ('胖头鱼头', '1个(约1000g)', '主料'), ('剁辣椒', '100g', '调料'),
                    ('姜', '1大块', '辅料'), ('葱', '3根', '辅料'),
                    ('蒜', '5瓣', '辅料'), ('料酒', '2勺', '调料'),
                    ('蒸鱼豉油', '2勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鱼头去腮洗净，从头顶劈开但不要劈断，抹上盐和料酒腌制15分钟',
                    '姜切片，葱切段，蒜切末，铺在盘底，鱼头放在上面',
                    '剁辣椒均匀铺在鱼头上，淋上蒸鱼豉油',
                    '蒸锅水开后放入鱼头，大火蒸12-15分钟',
                    '出锅后撒上葱花，锅中烧热油淋在鱼头上激出香味',
                ]
            },
        ]
    },
    {
        'cuisine_name': '鲁菜',
        'dishes': [
            {
                'name': '糖醋鲤鱼', 'cooking_time': 35, 'difficulty': '困难', 'taste': '酸甜',
                'description': '山东名菜，外酥里嫩，造型优美，酸甜可口',
                'tips': '鲤鱼改刀要深至骨；炸制时分两次，第一次定型第二次复炸酥脆',
                'ingredients': [
                    ('鲤鱼', '1条(约750g)', '主料'), ('番茄酱', '3勺', '调料'),
                    ('白糖', '3勺', '调料'), ('白醋', '2勺', '调料'),
                    ('淀粉', '适量', '辅料'), ('葱姜蒜', '各适量', '辅料'),
                    ('料酒', '1勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鱼宰杀干净，在鱼身两面打牡丹花刀（每面5-6刀深至骨）',
                    '用盐和料酒腌鱼10分钟，均匀裹上干淀粉',
                    '锅中油温七成热，提着鱼尾将鱼身放入油中炸定型',
                    '捞出后待油温升至八成热，复炸至金黄酥脆装盘',
                    '另起锅放油，炒香葱姜蒜末，加番茄酱、白糖、白醋和少许水',
                    '煮至汤汁浓稠，浇在鱼身上即可',
                ]
            },
        ]
    },
    {
        'cuisine_name': '东北菜',
        'dishes': [
            {
                'name': '锅包肉', 'cooking_time': 30, 'difficulty': '中等', 'taste': '酸甜酥脆',
                'description': '东北经典名菜，外酥里嫩，酸甜适口，老少皆宜',
                'tips': '肉片要切得薄而均匀；面糊浓度适中；一定要复炸才酥脆',
                'ingredients': [
                    ('猪里脊肉', '300g', '主料'), ('土豆淀粉', '100g', '辅料'),
                    ('白糖', '3勺', '调料'), ('白醋', '2勺', '调料'),
                    ('胡萝卜', '半根', '辅料'), ('葱姜', '各适量', '辅料'),
                    ('料酒', '1勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '里脊肉切3mm薄片，加料酒和盐腌制10分钟',
                    '土豆淀粉加水泡透后倒掉上层清水，调成浓稠的淀粉糊',
                    '肉片裹匀淀粉糊，油温六成热一片片下锅炸至浮起捞出',
                    '油温升至八成热，复炸至金黄酥脆捞出',
                    '锅中少许油，加白糖、白醋、少许盐煮成酸甜汁',
                    '放入炸好的肉片、胡萝卜丝、葱姜丝快速翻炒均匀出锅',
                ]
            },
        ]
    },
    {
        'cuisine_name': '北京菜',
        'dishes': [
            {
                'name': '京酱肉丝', 'cooking_time': 20, 'difficulty': '简单', 'taste': '咸甜酱香',
                'description': '北京传统名菜，肉丝嫩滑，酱香浓郁，用豆腐皮卷着吃',
                'tips': '甜面酱要用小火慢炒出香；肉丝要顺纹切保证嫩滑',
                'ingredients': [
                    ('猪里脊肉', '300g', '主料'), ('甜面酱', '3勺', '调料'),
                    ('豆腐皮', '2张', '辅料'), ('大葱', '1根', '辅料'),
                    ('黄瓜', '1根', '辅料'), ('料酒', '1勺', '调料'),
                    ('淀粉', '1勺', '辅料'), ('白糖', '1勺', '调料'),
                ],
                'steps': [
                    '里脊肉切丝，加料酒、淀粉抓匀腌制10分钟',
                    '大葱取葱白切丝，黄瓜切丝，豆腐皮切成方块',
                    '锅中放油，肉丝滑炒至变色盛出',
                    '锅中留底油，小火炒香甜面酱，加白糖调味',
                    '放入肉丝翻炒均匀，使每条肉丝都裹上酱汁',
                    '豆腐皮铺开，放葱丝、黄瓜丝和肉丝，卷起来吃',
                ]
            },
        ]
    },
]


def seed():
    with app.app_context():
        db.create_all()

        # 创建管理员
        if not AdminUser.query.filter_by(username='admin').first():
            admin = AdminUser(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            print('管理员账号创建: admin / admin123')

        # 创建菜系
        for c in CUISINES:
            if not Cuisine.query.filter_by(name=c['name']).first():
                db.session.add(Cuisine(**c))
        db.session.commit()
        print(f'已创建 {len(CUISINES)} 个菜系')

        # 创建菜谱
        dish_count = 0
        for group in SAMPLE_DISHES:
            cuisine = Cuisine.query.filter_by(name=group['cuisine_name']).first()
            if not cuisine:
                continue
            for d in group['dishes']:
                existing = Dish.query.filter_by(name=d['name'], cuisine_id=cuisine.id).first()
                if existing:
                    continue
                dish = Dish(
                    name=d['name'],
                    cuisine_id=cuisine.id,
                    province=cuisine.province,
                    cooking_time=d['cooking_time'],
                    difficulty=d['difficulty'],
                    taste=d['taste'],
                    description=d['description'],
                    tips=d['tips'],
                )
                db.session.add(dish)
                db.session.flush()

                for i, (name, amount, itype) in enumerate(d['ingredients']):
                    db.session.add(Ingredient(
                        dish_id=dish.id, name=name, amount=amount,
                        type=itype, sort_order=i
                    ))

                for i, content in enumerate(d['steps']):
                    db.session.add(Step(
                        dish_id=dish.id, step_number=i + 1, content=content
                    ))

                dish_count += 1

        db.session.commit()
        print(f'已创建 {dish_count} 道菜谱')
        print('种子数据导入完成!')


if __name__ == '__main__':
    seed()
```

- [ ] **Step 2: 运行种子数据脚本**

```bash
python data/seed_data.py
```
Expected: 输出创建了15个菜系、约8道菜谱，管理员账号 admin/admin123

---

## Phase 2: Flask API 接口

### Task 5: API Blueprint + 公共工具

**Files:**
- Create: `api/__init__.py`
- Create: `api/auth_utils.py`
- Create: `services/upload_service.py`

- [ ] **Step 1: 创建 api/__init__.py**

```python
from flask import Blueprint

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

from api.cuisines import *
from api.dishes import *
from api.search import *
from api.auth import *
from api.user import *
```

- [ ] **Step 2: 创建 api/auth_utils.py (JWT 工具)**

```python
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g, current_app
from models.user import User


def create_token(user_id):
    config = current_app.config
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=config['JWT_EXPIRATION_HOURS']),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, config['JWT_SECRET'], algorithm='HS256')


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'code': 401, 'msg': '请先登录'}), 401
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
            user = User.query.get(payload['user_id'])
            if not user:
                return jsonify({'code': 401, 'msg': '用户不存在'}), 401
            g.current_user = user
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 401, 'msg': '登录已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 401, 'msg': '无效的登录凭证'}), 401
        return f(*args, **kwargs)
    return decorated


def optional_login(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        g.current_user = None
        if token:
            try:
                payload = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
                g.current_user = User.query.get(payload['user_id'])
            except Exception:
                pass
        return f(*args, **kwargs)
    return decorated
```

- [ ] **Step 3: 创建 services/upload_service.py**

```python
import os
import uuid
from werkzeug.utils import secure_filename
from PIL import Image

MAX_THUMB_SIZE = (800, 800)


def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def save_upload(file, upload_folder, allowed_extensions):
    if not file or not allowed_file(file.filename, allowed_extensions):
        return None, '不支持的文件格式'

    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(upload_folder, filename)

    img = Image.open(file)
    img.thumbnail(MAX_THUMB_SIZE)
    img.save(filepath, quality=85)

    return f'/static/uploads/{filename}', None


def delete_upload(filepath_relative, upload_folder):
    """根据相对路径删除文件"""
    if not filepath_relative:
        return
    full_path = os.path.join(upload_folder, os.path.basename(filepath_relative))
    if os.path.exists(full_path):
        os.remove(full_path)
```

- [ ] **Step 4: 更新 app.py 注册 API Blueprint**

```python
from flask import Flask
from flask_cors import CORS
from config import Config
from models import init_app
from api import api_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)
    init_app(app)
    app.register_blueprint(api_bp)
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
```

---

### Task 6: 菜系 API

**Files:**
- Create: `api/cuisines.py`

- [ ] **Step 1: 创建 api/cuisines.py**

```python
from flask import jsonify
from api import api_bp
from models.cuisine import Cuisine
from models.dish import Dish


@api_bp.route('/cuisines', methods=['GET'])
def get_cuisines():
    cuisines = Cuisine.query.order_by(Cuisine.sort_order).all()
    return jsonify({
        'code': 200,
        'data': [c.to_dict() for c in cuisines]
    })


@api_bp.route('/cuisines/<int:cuisine_id>', methods=['GET'])
def get_cuisine(cuisine_id):
    cuisine = Cuisine.query.get(cuisine_id)
    if not cuisine:
        return jsonify({'code': 404, 'msg': '菜系不存在'}), 404
    return jsonify({
        'code': 200,
        'data': cuisine.to_dict()
    })
```

- [ ] **Step 2: 验证接口**

```bash
# 启动服务器后测试
curl http://localhost:5000/api/v1/cuisines
```
Expected: 返回含15个菜系的JSON数组

---

### Task 7: 菜谱 API

**Files:**
- Create: `api/dishes.py`
- Create: `services/dish_service.py`

- [ ] **Step 1: 创建 services/dish_service.py**

```python
from models.dish import Dish
from models.favorite import Favorite


def get_dish_list(cuisine_id=None, page=1, page_size=20):
    query = Dish.query.filter_by(status='上架')
    if cuisine_id:
        query = query.filter_by(cuisine_id=cuisine_id)
    total = query.count()
    dishes = query.order_by(Dish.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        'list': [d.to_dict() for d in dishes],
        'total': total,
        'page': page,
        'page_size': page_size,
        'total_pages': (total + page_size - 1) // page_size
    }


def get_dish_detail(dish_id, user=None):
    dish = Dish.query.get(dish_id)
    if not dish or dish.status != '上架':
        return None
    dish.view_count += 1
    from models import db
    db.session.add(dish)
    data = dish.to_detail_dict()
    if user:
        fav = Favorite.query.filter_by(user_id=user.id, dish_id=dish_id).first()
        data['is_favorited'] = fav is not None
    else:
        data['is_favorited'] = False
    return data


def get_recommend_dishes(count=6):
    import random
    dishes = Dish.query.filter_by(status='上架').all()
    selected = random.sample(dishes, min(count, len(dishes)))
    return [d.to_dict() for d in selected]


def get_hot_dishes(count=10):
    dishes = Dish.query.filter_by(status='上架').order_by(Dish.view_count.desc()).limit(count).all()
    return [d.to_dict() for d in dishes]
```

- [ ] **Step 2: 创建 api/dishes.py**

```python
from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import login_required, optional_login
from services.dish_service import (
    get_dish_list, get_dish_detail, get_recommend_dishes, get_hot_dishes
)


@api_bp.route('/dishes', methods=['GET'])
def list_dishes():
    cuisine_id = request.args.get('cuisine_id', type=int)
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    result = get_dish_list(cuisine_id=cuisine_id, page=page, page_size=page_size)
    return jsonify({'code': 200, 'data': result})


@api_bp.route('/dishes/recommend', methods=['GET'])
def recommend_dishes():
    data = get_recommend_dishes()
    return jsonify({'code': 200, 'data': data})


@api_bp.route('/dishes/hot', methods=['GET'])
def hot_dishes():
    data = get_hot_dishes()
    return jsonify({'code': 200, 'data': data})


@api_bp.route('/dishes/<int:dish_id>', methods=['GET'])
@optional_login
def dish_detail(dish_id):
    data = get_dish_detail(dish_id, user=g.current_user)
    if not data:
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404
    return jsonify({'code': 200, 'data': data})
```

- [ ] **Step 3: 验证接口**

```bash
curl http://localhost:5000/api/v1/dishes/recommend
curl "http://localhost:5000/api/v1/dishes?cuisine_id=1"
curl http://localhost:5000/api/v1/dishes/1
```

---

### Task 8: 搜索 API

**Files:**
- Create: `api/search.py`

- [ ] **Step 1: 创建 api/search.py**

```python
from flask import jsonify, request
from sqlalchemy import or_
from api import api_bp
from models.dish import Dish
from models.cuisine import Cuisine


@api_bp.route('/search', methods=['GET'])
def search():
    q = request.args.get('q', '').strip()
    search_type = request.args.get('type', 'all')
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)

    if not q:
        return jsonify({'code': 200, 'data': {'list': [], 'total': 0}})

    query = Dish.query.filter_by(status='上架')

    if search_type == 'dish':
        query = query.filter(Dish.name.like(f'%{q}%'))
    elif search_type == 'province':
        query = query.filter(Dish.province.like(f'%{q}%'))
    elif search_type == 'cuisine':
        cuisine_ids = Cuisine.query.filter(Cuisine.name.like(f'%{q}%')).with_entities(Cuisine.id)
        query = query.filter(Dish.cuisine_id.in_(cuisine_ids))
    else:
        cuisine_ids = Cuisine.query.filter(Cuisine.name.like(f'%{q}%')).with_entities(Cuisine.id)
        query = query.filter(or_(
            Dish.name.like(f'%{q}%'),
            Dish.province.like(f'%{q}%'),
            Dish.cuisine_id.in_(cuisine_ids)
        ))

    total = query.count()
    dishes = query.order_by(Dish.view_count.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return jsonify({
        'code': 200,
        'data': {
            'list': [d.to_dict() for d in dishes],
            'total': total,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/search/hot-tags', methods=['GET'])
def hot_search_tags():
    tags = [
        {'name': '全国名菜', 'type': 'all'},
        {'name': '麻婆豆腐', 'type': 'dish'},
        {'name': '川菜', 'type': 'cuisine'},
        {'name': '广东', 'type': 'province'},
        {'name': '家乡特色菜', 'type': 'all'},
        {'name': '新手菜', 'type': 'dish'},
        {'name': '快手菜', 'type': 'dish'},
        {'name': '粤菜', 'type': 'cuisine'},
    ]
    return jsonify({'code': 200, 'data': tags})
```

- [ ] **Step 2: 验证搜索**

```bash
curl "http://localhost:5000/api/v1/search?q=豆腐"
curl "http://localhost:5000/api/v1/search?q=川菜&type=cuisine"
curl http://localhost:5000/api/v1/search/hot-tags
```

---

### Task 9: 收藏 & 浏览历史 API

**Files:**
- Create: `api/user.py`

- [ ] **Step 1: 创建 api/user.py (收藏 + 历史)**

```python
from datetime import datetime
from flask import jsonify, request, g
from api import api_bp
from api.auth_utils import login_required
from models import db
from models.favorite import Favorite
from models.browse_history import BrowseHistory
from models.dish import Dish


@api_bp.route('/favorites', methods=['GET'])
@login_required
def get_favorites():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    query = Favorite.query.filter_by(user_id=g.current_user.id)
    total = query.count()
    favorites = query.order_by(Favorite.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    return jsonify({
        'code': 200,
        'data': {
            'list': [f.to_dict() for f in favorites],
            'total': total,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/favorites/<int:dish_id>', methods=['POST'])
@login_required
def toggle_favorite(dish_id):
    dish = Dish.query.get(dish_id)
    if not dish or dish.status != '上架':
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404

    fav = Favorite.query.filter_by(user_id=g.current_user.id, dish_id=dish_id).first()
    if fav:
        db.session.delete(fav)
        dish.fav_count = max(0, dish.fav_count - 1)
        db.session.add(dish)
        db.session.commit()
        return jsonify({'code': 200, 'data': {'is_favorited': False}, 'msg': '已取消收藏'})
    else:
        fav = Favorite(user_id=g.current_user.id, dish_id=dish_id)
        db.session.add(fav)
        dish.fav_count += 1
        db.session.add(dish)
        db.session.commit()
        return jsonify({'code': 200, 'data': {'is_favorited': True}, 'msg': '收藏成功'})


@api_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    # 去重：同一菜谱保留最新浏览记录
    subquery = db.session.query(
        BrowseHistory.dish_id,
        db.func.max(BrowseHistory.created_at).label('max_created')
    ).filter_by(user_id=g.current_user.id).group_by(BrowseHistory.dish_id).subquery()
    query = BrowseHistory.query.join(
        subquery,
        db.and_(
            BrowseHistory.dish_id == subquery.c.dish_id,
            BrowseHistory.created_at == subquery.c.max_created
        )
    ).filter_by(user_id=g.current_user.id)
    total = query.count()
    histories = query.order_by(BrowseHistory.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    return jsonify({
        'code': 200,
        'data': {
            'list': [h.to_dict() for h in histories],
            'total': total,
            'page': page,
            'page_size': page_size
        }
    })


@api_bp.route('/history/<int:dish_id>', methods=['POST'])
@login_required
def record_history(dish_id):
    dish = Dish.query.get(dish_id)
    if not dish:
        return jsonify({'code': 404, 'msg': '菜谱不存在'}), 404
    history = BrowseHistory(user_id=g.current_user.id, dish_id=dish_id)
    db.session.add(history)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已记录浏览'})
```

---

### Task 10: 微信登录 API

**Files:**
- Create: `api/auth.py`
- Create: `services/user_service.py`

- [ ] **Step 1: 创建 services/user_service.py**

```python
import requests
from datetime import datetime
from models import db
from models.user import User


def wechat_login(code, appid, secret):
    """调用微信接口换取openid"""
    url = 'https://api.weixin.qq.com/sns/jscode2session'
    params = {
        'appid': appid,
        'secret': secret,
        'js_code': code,
        'grant_type': 'authorization_code'
    }
    resp = requests.get(url, params=params, timeout=10)
    data = resp.json()
    if 'errcode' in data and data['errcode'] != 0:
        return None, data.get('errmsg', '微信登录失败')
    return data, None


def get_or_create_user(openid, nickname='微信用户', avatar=''):
    """根据openid查找或创建用户"""
    user = User.query.filter_by(openid=openid).first()
    if user:
        user.last_login = datetime.utcnow()
        if nickname != '微信用户':
            user.nickname = nickname
        if avatar:
            user.avatar = avatar
    else:
        user = User(openid=openid, nickname=nickname, avatar=avatar)
    db.session.add(user)
    db.session.commit()
    return user
```

- [ ] **Step 2: 创建 api/auth.py**

```python
from flask import jsonify, request, current_app
from api import api_bp
from api.auth_utils import create_token, login_required
from services.user_service import wechat_login, get_or_create_user


@api_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    code = data.get('code')
    nickname = data.get('nickname', '微信用户')
    avatar = data.get('avatar', '')

    if not code:
        return jsonify({'code': 400, 'msg': '缺少登录凭证code'}), 400

    config = current_app.config
    wx_data, error = wechat_login(code, config['WECHAT_APPID'], config['WECHAT_SECRET'])

    if error:
        # 开发环境无真实AppID时使用code作为模拟openid
        if config['WECHAT_APPID'] == 'your-appid':
            openid = f"dev_{code}"
        else:
            return jsonify({'code': 500, 'msg': f'微信登录失败: {error}'}), 500
    else:
        openid = wx_data['openid']

    user = get_or_create_user(openid, nickname, avatar)
    token = create_token(user.id)

    return jsonify({
        'code': 200,
        'data': {
            'token': token,
            'user': user.to_dict()
        },
        'msg': '登录成功'
    })


@api_bp.route('/user/profile', methods=['GET'])
@login_required
def get_profile():
    from flask import g
    return jsonify({
        'code': 200,
        'data': g.current_user.to_dict()
    })
```

---

## Phase 3: 管理后台

### Task 11: 管理后台 Blueprint + 登录

**Files:**
- Create: `admin/__init__.py`
- Create: `admin/auth.py`
- Create: `admin/templates/base.html`
- Create: `admin/templates/login.html`
- Update: `app.py`

- [ ] **Step 1: 创建 admin/__init__.py**

```python
from flask import Blueprint

admin_bp = Blueprint('admin', __name__, url_prefix='/admin', template_folder='templates')

from admin import routes
```

- [ ] **Step 2: 创建 admin/auth.py**

```python
from functools import wraps
from flask import session, redirect, url_for


def admin_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated
```

- [ ] **Step 3: 创建 admin/templates/base.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}菜谱管理后台{% endblock %}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
               background: #f5f5f5; color: #333; }
        .header { background: #FF6B35; color: #fff; padding: 0 20px; height: 56px;
                  display: flex; align-items: center; justify-content: space-between; }
        .header h1 { font-size: 18px; }
        .header a { color: #fff; text-decoration: none; margin-left: 16px; font-size: 14px; }
        .sidebar { width: 200px; background: #fff; position: fixed; top: 56px; bottom: 0;
                   left: 0; border-right: 1px solid #e0e0e0; padding: 16px 0; }
        .sidebar a { display: block; padding: 12px 24px; color: #333; text-decoration: none;
                     font-size: 14px; }
        .sidebar a:hover, .sidebar a.active { background: #FFF0E6; color: #FF6B35; }
        .main { margin-left: 200px; padding: 24px; }
        .card { background: #fff; border-radius: 8px; padding: 20px; margin-bottom: 16px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
        .btn { padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer;
               font-size: 14px; }
        .btn-primary { background: #FF6B35; color: #fff; }
        .btn-danger { background: #e74c3c; color: #fff; }
        .btn-sm { padding: 4px 10px; font-size: 12px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid #f0f0f0;
                 font-size: 14px; }
        th { font-weight: 600; color: #666; background: #fafafa; }
        .badge { padding: 2px 8px; border-radius: 10px; font-size: 12px; }
        .badge-success { background: #e8f5e9; color: #4CAF50; }
        .badge-secondary { background: #f5f5f5; color: #999; }
        input, select, textarea { padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px;
                                  font-size: 14px; width: 100%; max-width: 400px; }
        textarea { min-height: 80px; }
        .form-group { margin-bottom: 12px; }
        .form-group label { display: block; margin-bottom: 4px; font-size: 14px; color: #666; }
        .flash-msg { padding: 10px 16px; border-radius: 4px; margin-bottom: 12px; }
        .flash-success { background: #e8f5e9; color: #2e7d32; }
        .flash-error { background: #ffebee; color: #c62828; }
        .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
        .stat-num { font-size: 32px; font-weight: bold; color: #FF6B35; }
        .stat-label { color: #999; font-size: 14px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>菜谱管理后台</h1>
        <div>
            <a href="{{ url_for('admin.dashboard') }}">首页</a>
            <a href="{{ url_for('admin.cuisines') }}">菜系管理</a>
            <a href="{{ url_for('admin.dishes') }}">菜谱管理</a>
            <a href="{{ url_for('admin.logout') }}">退出</a>
        </div>
    </div>
    <div class="main">
        {% block content %}{% endblock %}
    </div>
</body>
</html>
```

- [ ] **Step 4: 创建 admin/templates/login.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>管理员登录</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, sans-serif; background: #f5f5f5;
               display: flex; justify-content: center; align-items: center; min-height: 100vh; }
        .login-box { background: #fff; padding: 40px; border-radius: 12px; width: 360px;
                     box-shadow: 0 4px 20px rgba(0,0,0,0.08); }
        .login-box h2 { text-align: center; color: #FF6B35; margin-bottom: 24px; }
        .form-group { margin-bottom: 16px; }
        .form-group label { display: block; margin-bottom: 6px; color: #666; font-size: 14px; }
        .form-group input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 6px;
                            font-size: 14px; }
        .btn { width: 100%; padding: 10px; background: #FF6B35; color: #fff; border: none;
               border-radius: 6px; font-size: 16px; cursor: pointer; }
        .error { background: #ffebee; color: #c62828; padding: 10px; border-radius: 4px;
                 margin-bottom: 12px; font-size: 14px; }
    </style>
</head>
<body>
    <div class="login-box">
        <h2>菜谱管理后台</h2>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <form method="post">
            <div class="form-group">
                <label>用户名</label>
                <input type="text" name="username" required>
            </div>
            <div class="form-group">
                <label>密码</label>
                <input type="password" name="password" required>
            </div>
            <button type="submit" class="btn">登录</button>
        </form>
    </div>
</body>
</html>
```

- [ ] **Step 5: 创建 admin/routes.py (登录逻辑 + 仪表盘)**

```python
from flask import render_template, request, redirect, url_for, session
from admin import admin_bp
from admin.auth import admin_login_required
from models.admin_user import AdminUser
from models.cuisine import Cuisine
from models.dish import Dish
from models.user import User
from models import db


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        admin = AdminUser.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin.dashboard'))
        return render_template('login.html', error='用户名或密码错误')
    return render_template('login.html')


@admin_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('admin.login'))


@admin_bp.route('/')
@admin_login_required
def dashboard():
    dish_count = Dish.query.count()
    online_dish_count = Dish.query.filter_by(status='上架').count()
    cuisine_count = Cuisine.query.count()
    user_count = User.query.count()
    return render_template('dashboard.html',
                           dish_count=dish_count,
                           online_dish_count=online_dish_count,
                           cuisine_count=cuisine_count,
                           user_count=user_count)
```

- [ ] **Step 6: 更新 app.py 注册 Admin Blueprint**

```python
from flask import Flask
from flask_cors import CORS
from config import Config
from models import init_app
from api import api_bp
from admin import admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)
    init_app(app)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
```

---

### Task 12: 管理后台 - 仪表盘 + 菜系管理页面

**Files:**
- Create: `admin/templates/dashboard.html`
- Create: `admin/templates/cuisines.html`

- [ ] **Step 1: 创建 admin/templates/dashboard.html**

```html
{% extends "base.html" %}
{% block title %}数据面板 - 管理后台{% endblock %}
{% block content %}
<h2>数据面板</h2>
<div class="grid-2" style="margin-top:20px;">
    <div class="card">
        <div class="stat-num">{{ dish_count }}</div>
        <div class="stat-label">菜谱总数</div>
    </div>
    <div class="card">
        <div class="stat-num">{{ online_dish_count }}</div>
        <div class="stat-label">上架菜谱</div>
    </div>
    <div class="card">
        <div class="stat-num">{{ cuisine_count }}</div>
        <div class="stat-label">菜系数量</div>
    </div>
    <div class="card">
        <div class="stat-num">{{ user_count }}</div>
        <div class="stat-label">注册用户</div>
    </div>
</div>
{% endblock %}
```

- [ ] **Step 2: 创建 admin/templates/cuisines.html**

```html
{% extends "base.html" %}
{% block title %}菜系管理 - 管理后台{% endblock %}
{% block content %}
<h2>菜系管理</h2>
<div class="card" style="margin-top:16px;">
    <table>
        <thead>
            <tr><th>ID</th><th>名称</th><th>省份</th><th>简介</th><th>排序</th><th>菜谱数</th><th>操作</th></tr>
        </thead>
        <tbody>
            {% for c in cuisines %}
            <tr>
                <td>{{ c.id }}</td>
                <td>{{ c.name }}</td>
                <td>{{ c.province }}</td>
                <td>{{ c.description[:20] if c.description else '-' }}</td>
                <td>{{ c.sort_order }}</td>
                <td>{{ c.dishes.filter_by(status='上架').count() }}</td>
                <td>
                    <button class="btn btn-primary btn-sm">编辑</button>
                    <button class="btn btn-danger btn-sm" onclick="if(confirm('确定删除？'))location.href='{{ url_for('admin.delete_cuisine', cuisine_id=c.id) }}'">删除</button>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
<h3 style="margin-top:20px;">添加菜系</h3>
<div class="card">
    <form method="post">
        <div class="form-group">
            <label>菜系名称</label><input type="text" name="name" required>
        </div>
        <div class="form-group">
            <label>所属省份</label><input type="text" name="province" required>
        </div>
        <div class="form-group">
            <label>简介</label><textarea name="description"></textarea>
        </div>
        <div class="form-group">
            <label>排序</label><input type="number" name="sort_order" value="0">
        </div>
        <button type="submit" class="btn btn-primary">添加菜系</button>
    </form>
</div>
{% endblock %}
```

- [ ] **Step 3: 在 admin/routes.py 中添加菜系管理路由**

```python
@admin_bp.route('/cuisines', methods=['GET', 'POST'])
@admin_login_required
def cuisines():
    if request.method == 'POST':
        name = request.form.get('name', '')
        province = request.form.get('province', '')
        description = request.form.get('description', '')
        sort_order = request.form.get('sort_order', 0, type=int)
        if name and province:
            cuisine = Cuisine(name=name, province=province,
                              description=description, sort_order=sort_order)
            db.session.add(cuisine)
            db.session.commit()
    cuisines = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('cuisines.html', cuisines=cuisines)


@admin_bp.route('/cuisines/<int:cuisine_id>/delete')
@admin_login_required
def delete_cuisine(cuisine_id):
    cuisine = Cuisine.query.get(cuisine_id)
    if cuisine:
        db.session.delete(cuisine)
        db.session.commit()
    return redirect(url_for('admin.cuisines'))
```

---

### Task 13: 管理后台 - 菜谱管理页面

**Files:**
- Create: `admin/templates/dishes.html`
- Update: `admin/routes.py`

- [ ] **Step 1: 创建 admin/templates/dishes.html**

```html
{% extends "base.html" %}
{% block title %}菜谱管理 - 管理后台{% endblock %}
{% block content %}
<h2>菜谱管理</h2>
<div class="card" style="margin-top:16px;">
    <table>
        <thead>
            <tr><th>ID</th><th>封面</th><th>菜名</th><th>菜系</th><th>难度</th><th>时长</th><th>浏览</th><th>收藏</th><th>状态</th><th>操作</th></tr>
        </thead>
        <tbody>
            {% for d in dishes %}
            <tr>
                <td>{{ d.id }}</td>
                <td>
                    {% if d.cover_image %}
                    <img src="{{ d.cover_image }}" style="width:50px;height:50px;border-radius:4px;object-fit:cover;">
                    {% else %}
                    <span style="color:#ccc;">无图</span>
                    {% endif %}
                </td>
                <td>{{ d.name }}</td>
                <td>{{ d.cuisine.name if d.cuisine else '-' }}</td>
                <td>{{ d.difficulty }}</td>
                <td>{{ d.cooking_time }}分钟</td>
                <td>{{ d.view_count }}</td>
                <td>{{ d.fav_count }}</td>
                <td>
                    <span class="badge {{ 'badge-success' if d.status == '上架' else 'badge-secondary' }}">
                        {{ d.status }}
                    </span>
                </td>
                <td>
                    <a href="{{ url_for('admin.toggle_dish', dish_id=d.id) }}"
                       class="btn btn-sm {{ 'btn-primary' if d.status == '下架' else '' }}">
                        {{ '上架' if d.status == '下架' else '下架' }}
                    </a>
                    <a href="{{ url_for('admin.delete_dish', dish_id=d.id) }}"
                       class="btn btn-danger btn-sm"
                       onclick="return confirm('确定删除？')">删除</a>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>

<h3 style="margin-top:20px;">添加菜谱</h3>
<div class="card">
    <form method="post" enctype="multipart/form-data">
        <div class="grid-2">
            <div class="form-group">
                <label>菜品名称</label><input type="text" name="name" required>
            </div>
            <div class="form-group">
                <label>所属菜系</label>
                <select name="cuisine_id" required>
                    <option value="">请选择</option>
                    {% for c in cuisines %}
                    <option value="{{ c.id }}">{{ c.name }} ({{ c.province }})</option>
                    {% endfor %}
                </select>
            </div>
            <div class="form-group">
                <label>烹饪时长(分钟)</label><input type="number" name="cooking_time" value="30">
            </div>
            <div class="form-group">
                <label>难度等级</label>
                <select name="difficulty">
                    <option value="简单">简单</option>
                    <option value="中等" selected>中等</option>
                    <option value="困难">困难</option>
                </select>
            </div>
            <div class="form-group">
                <label>口味特点</label><input type="text" name="taste">
            </div>
            <div class="form-group">
                <label>封面图片</label><input type="file" name="cover_image" accept="image/*">
            </div>
        </div>
        <div class="form-group">
            <label>菜品简介</label><textarea name="description"></textarea>
        </div>
        <div class="form-group">
            <label>烹饪小贴士</label><textarea name="tips"></textarea>
        </div>
        <h4 style="margin-top:16px;">食材清单 (每行一个: 食材名,用量,类型)</h4>
        <div class="form-group">
            <textarea name="ingredients" rows="5" placeholder="豆腐,500g,主料&#10;豆瓣酱,2勺,调料&#10;花椒粉,适量,调料"></textarea>
        </div>
        <h4 style="margin-top:16px;">烹饪步骤 (每行一个步骤)</h4>
        <div class="form-group">
            <textarea name="steps" rows="5" placeholder="豆腐切块焯水2分钟&#10;锅中放油炒肉末&#10;加入豆瓣酱炒出红油"></textarea>
        </div>
        <button type="submit" class="btn btn-primary">添加菜谱</button>
    </form>
</div>
{% endblock %}
```

- [ ] **Step 2: 更新 admin/routes.py 添加菜谱管理路由**

```python
import os
from flask import current_app
from werkzeug.utils import secure_filename
from models.ingredient import Ingredient
from models.step import Step
from services.upload_service import save_upload, allowed_file, delete_upload


@admin_bp.route('/dishes', methods=['GET', 'POST'])
@admin_login_required
def dishes():
    if request.method == 'POST':
        name = request.form.get('name', '')
        cuisine_id = request.form.get('cuisine_id', type=int)
        if name and cuisine_id:
            cuisine = Cuisine.query.get(cuisine_id)
            dish = Dish(
                name=name,
                cuisine_id=cuisine_id,
                province=cuisine.province if cuisine else '',
                cooking_time=request.form.get('cooking_time', 30, type=int),
                difficulty=request.form.get('difficulty', '中等'),
                taste=request.form.get('taste', ''),
                description=request.form.get('description', ''),
                tips=request.form.get('tips', ''),
            )
            # 处理封面图片
            file = request.files.get('cover_image')
            if file and file.filename:
                url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                     current_app.config['ALLOWED_EXTENSIONS'])
                if url:
                    dish.cover_image = url

            db.session.add(dish)
            db.session.flush()

            # 处理食材
            ingredients_text = request.form.get('ingredients', '')
            for i, line in enumerate(ingredients_text.strip().split('\n')):
                line = line.strip()
                if line:
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 2:
                        db.session.add(Ingredient(
                            dish_id=dish.id,
                            name=parts[0],
                            amount=parts[1] if len(parts) > 1 else '',
                            type=parts[2] if len(parts) > 2 else '主料',
                            sort_order=i
                        ))

            # 处理步骤
            steps_text = request.form.get('steps', '')
            for i, line in enumerate(steps_text.strip().split('\n')):
                line = line.strip()
                if line:
                    db.session.add(Step(
                        dish_id=dish.id,
                        step_number=i + 1,
                        content=line
                    ))

            db.session.commit()

    dishes = Dish.query.order_by(Dish.id.desc()).all()
    cuisines = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('dishes.html', dishes=dishes, cuisines=cuisines)


@admin_bp.route('/dishes/<int:dish_id>/toggle')
@admin_login_required
def toggle_dish(dish_id):
    dish = Dish.query.get(dish_id)
    if dish:
        dish.status = '下架' if dish.status == '上架' else '上架'
        db.session.add(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))


@admin_bp.route('/dishes/<int:dish_id>/delete')
@admin_login_required
def delete_dish(dish_id):
    dish = Dish.query.get(dish_id)
    if dish:
        # 删除封面图
        if dish.cover_image:
            delete_upload(dish.cover_image, current_app.config['UPLOAD_FOLDER'])
        # 删除关联食材和步骤
        Ingredient.query.filter_by(dish_id=dish_id).delete()
        Step.query.filter_by(dish_id=dish_id).delete()
        db.session.delete(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))
```

---

## Phase 4: 微信小程序前端

### Task 14: 小程序项目骨架

**Files:**
- Create: `miniprogram/app.js`
- Create: `miniprogram/app.json`
- Create: `miniprogram/app.wxss`
- Create: `miniprogram/project.config.json`
- Create: `miniprogram/utils/api.js`
- Create: `miniprogram/utils/auth.js`

- [ ] **Step 1: 创建 miniprogram/app.json**

```json
{
  "pages": [
    "pages/index/index",
    "pages/category/category",
    "pages/search/search",
    "pages/profile/profile",
    "pages/detail/detail"
  ],
  "window": {
    "backgroundTextStyle": "dark",
    "navigationBarBackgroundColor": "#FF6B35",
    "navigationBarTitleText": "全国特色菜",
    "navigationBarTextStyle": "white"
  },
  "tabBar": {
    "color": "#999999",
    "selectedColor": "#FF6B35",
    "backgroundColor": "#ffffff",
    "borderStyle": "black",
    "list": [
      {
        "pagePath": "pages/index/index",
        "text": "首页",
        "iconPath": "images/home.png",
        "selectedIconPath": "images/home-active.png"
      },
      {
        "pagePath": "pages/category/category",
        "text": "分类",
        "iconPath": "images/category.png",
        "selectedIconPath": "images/category-active.png"
      },
      {
        "pagePath": "pages/search/search",
        "text": "搜索",
        "iconPath": "images/search.png",
        "selectedIconPath": "images/search-active.png"
      },
      {
        "pagePath": "pages/profile/profile",
        "text": "我的",
        "iconPath": "images/profile.png",
        "selectedIconPath": "images/profile-active.png"
      }
    ]
  },
  "sitemapLocation": "sitemap.json"
}
```

- [ ] **Step 2: 创建 miniprogram/app.js**

```javascript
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
    baseUrl: 'http://localhost:5000/api/v1'
  }
});
```

- [ ] **Step 3: 创建 miniprogram/app.wxss**

```css
/* 全局样式 - 暖橙美食风 */
page {
  --primary: #FF6B35;
  --primary-light: #FF8C5A;
  --bg-light: #FFF5F0;
  --bg-lighter: #FFF0E6;
  --text: #333333;
  --text-light: #999999;
  --white: #ffffff;
  --border: #f0f0f0;

  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: 14px;
  color: var(--text);
  background-color: #f5f5f5;
}

.container { padding: 16rpx 24rpx; }
.card {
  background: var(--white);
  border-radius: 16rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
  box-shadow: 0 2rpx 12rpx rgba(0,0,0,0.04);
}
.section-title {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 16rpx;
}
</style>
```

- [ ] **Step 4: 创建 miniprogram/utils/api.js**

```javascript
const app = getApp();

const request = (url, method = 'GET', data = {}) => {
  return new Promise((resolve, reject) => {
    wx.request({
      url: app.globalData.baseUrl + url,
      method,
      data,
      header: {
        'Content-Type': 'application/json',
        'Authorization': app.globalData.token ? 'Bearer ' + app.globalData.token : ''
      },
      success(res) {
        if (res.statusCode === 200 && res.data.code === 200) {
          resolve(res.data.data);
        } else if (res.statusCode === 401) {
          wx.removeStorageSync('token');
          app.globalData.isLogin = false;
          reject(new Error(res.data.msg || '请先登录'));
        } else {
          reject(new Error(res.data.msg || '请求失败'));
        }
      },
      fail(err) {
        reject(new Error('网络请求失败'));
      }
    });
  });
};

module.exports = {
  get: (url, data) => request(url, 'GET', data),
  post: (url, data) => request(url, 'POST', data)
};
```

- [ ] **Step 5: 创建 miniprogram/utils/auth.js**

```javascript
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

const getUserProfile = () => {
  return new Promise((resolve, reject) => {
    wx.getUserProfile({
      desc: '用于完善用户资料',
      success(res) {
        resolve(res.userInfo);
      },
      fail(err) {
        reject(err);
      }
    });
  });
};

module.exports = { login, logout, getUserProfile };
```

---

### Task 15: 首页 (index)

**Files:**
- Create: `miniprogram/pages/index/index.js`
- Create: `miniprogram/pages/index/index.wxml`
- Create: `miniprogram/pages/index/index.wxss`

- [ ] **Step 1: 创建 miniprogram/pages/index/index.js**

```javascript
const api = require('../../utils/api');

Page({
  data: {
    banners: [],
    cuisines: [],
    recommends: [],
    hotTags: []
  },

  onLoad() {
    this.loadData();
  },

  onPullDownRefresh() {
    this.loadData().then(() => wx.stopPullDownRefresh());
  },

  loadData() {
    return Promise.all([
      api.get('/dishes/hot').then(data => this.setData({ banners: data.slice(0, 5) })),
      api.get('/cuisines').then(data => this.setData({ cuisines: data })),
      api.get('/dishes/recommend').then(data => this.setData({ recommends: data })),
      api.get('/search/hot-tags').then(data => this.setData({ hotTags: data }))
    ]).catch(() => {});
  },

  onSearchTap() {
    wx.switchTab({ url: '/pages/search/search' });
  },

  onCuisineTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.switchTab({ url: `/pages/category/category?cuisine_id=${id}` });
  },

  onDishTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: `/pages/detail/detail?id=${id}` });
  },

  onQuickEntry(e) {
    const type = e.currentTarget.dataset.type;
    wx.switchTab({ url: `/pages/category/category?type=${type}` });
  }
});
```

- [ ] **Step 2: 创建 miniprogram/pages/index/index.wxml**

```xml
<view class="page">
  <!-- 搜索栏 -->
  <view class="search-bar card" bindtap="onSearchTap">
    <text class="search-icon">🔍</text>
    <text class="search-placeholder">搜索菜名、省份、菜系...</text>
  </view>

  <!-- 热门菜品轮播 -->
  <swiper class="banner" indicator-dots autoplay circular interval="4000">
    <block wx:for="{{banners}}" wx:key="id">
      <swiper-item>
        <view class="banner-item" bindtap="onDishTap" data-id="{{item.id}}">
          <image class="banner-img" src="{{item.cover_image}}" mode="aspectFill" lazy-load />
          <view class="banner-info">
            <text class="banner-name">{{item.name}}</text>
            <text class="banner-tag">{{item.cuisine_name}} · {{item.difficulty}}</text>
          </view>
        </view>
      </swiper-item>
    </block>
  </swiper>

  <!-- 菜系分类 -->
  <view class="cuisines-section card">
    <text class="section-title">📍 按菜系浏览</text>
    <scroll-view class="cuisine-scroll" scroll-x>
      <view class="cuisine-tag {{index === 0 ? 'active' : ''}}"
            wx:for="{{cuisines}}" wx:key="id"
            bindtap="onCuisineTap" data-id="{{item.id}}">
        <text>{{item.name}}</text>
      </view>
    </scroll-view>
    <view class="cuisine-grid">
      <view class="cuisine-item" wx:for="{{cuisines}}" wx:key="id" wx:if="{{index < 8}}"
            bindtap="onCuisineTap" data-id="{{item.id}}">
        <text class="cuisine-icon">{{item.name.slice(0,1)}}</text>
        <text class="cuisine-name">{{item.name}}</text>
      </view>
    </view>
  </view>

  <!-- 今日推荐 -->
  <view class="card">
    <text class="section-title">🍽️ 今日推荐</text>
    <view class="dish-list">
      <view class="dish-row" wx:for="{{recommends}}" wx:key="id"
            bindtap="onDishTap" data-id="{{item.id}}">
        <image class="dish-thumb" src="{{item.cover_image}}" mode="aspectFill" lazy-load />
        <view class="dish-info">
          <text class="dish-name">{{item.name}}</text>
          <text class="dish-meta">{{item.cuisine_name}} · ⏱ {{item.cooking_time}}分钟 · ⭐ {{item.difficulty}}</text>
          <text class="dish-taste">{{item.taste}}</text>
        </view>
      </view>
    </view>
  </view>

  <!-- 快捷入口 -->
  <view class="quick-entries card">
    <text class="section-title">快速入口</text>
    <view class="entry-grid">
      <view class="entry-item" bindtap="onQuickEntry" data-type="all">
        <text class="entry-icon">🍳</text>
        <text>八大菜系</text>
      </view>
      <view class="entry-item" bindtap="onQuickEntry" data-type="snack">
        <text class="entry-icon">🥟</text>
        <text>地方小吃</text>
      </view>
      <view class="entry-item" bindtap="onQuickEntry" data-type="trending">
        <text class="entry-icon">🔥</text>
        <text>网红特色菜</text>
      </view>
    </view>
  </view>
</view>
```

- [ ] **Step 3: 创建 miniprogram/pages/index/index.wxss**

```css
.page { padding-bottom: 20rpx; }
.search-bar {
  display: flex; align-items: center; padding: 20rpx 24rpx;
  margin: 16rpx 24rpx; background: var(--bg-light); border-radius: 40rpx;
}
.search-icon { margin-right: 12rpx; font-size: 28rpx; }
.search-placeholder { color: var(--text-light); font-size: 28rpx; }

.banner { height: 320rpx; margin: 0 24rpx 16rpx; border-radius: 16rpx; overflow: hidden; }
.banner-item { position: relative; height: 100%; }
.banner-img { width: 100%; height: 100%; background: #eee; }
.banner-info {
  position: absolute; bottom: 0; left: 0; right: 0;
  padding: 20rpx; background: linear-gradient(transparent, rgba(0,0,0,0.6));
  color: #fff;
}
.banner-name { font-size: 34rpx; font-weight: bold; display: block; }
.banner-tag { font-size: 22rpx; opacity: 0.9; }

.cuisine-scroll { white-space: nowrap; margin-bottom: 20rpx; }
.cuisine-tag {
  display: inline-block; padding: 8rpx 24rpx; margin-right: 12rpx;
  background: var(--bg-lighter); color: var(--primary); border-radius: 24rpx;
  font-size: 24rpx;
}
.cuisine-tag.active { background: var(--primary); color: #fff; }

.cuisine-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16rpx; }
.cuisine-item { text-align: center; padding: 16rpx 0; }
.cuisine-icon {
  display: inline-block; width: 80rpx; height: 80rpx; line-height: 80rpx;
  background: var(--bg-lighter); border-radius: 16rpx; font-size: 32rpx;
  margin-bottom: 8rpx; color: var(--primary);
}
.cuisine-name { font-size: 22rpx; color: var(--text); display: block; }

.dish-row {
  display: flex; gap: 16rpx; padding: 16rpx 0;
  border-bottom: 1rpx solid var(--border);
}
.dish-row:last-child { border-bottom: none; }
.dish-thumb {
  width: 180rpx; height: 140rpx; border-radius: 12rpx;
  background: #eee; flex-shrink: 0;
}
.dish-info { flex: 1; display: flex; flex-direction: column; justify-content: center; }
.dish-name { font-size: 30rpx; font-weight: 600; margin-bottom: 6rpx; }
.dish-meta { font-size: 22rpx; color: var(--text-light); margin-bottom: 4rpx; }
.dish-taste { font-size: 22rpx; color: var(--primary); }

.entry-grid { display: flex; justify-content: space-around; }
.entry-item { text-align: center; font-size: 24rpx; }
.entry-icon { display: block; font-size: 48rpx; margin-bottom: 8rpx; }
```

---

### Task 16: 分类页 (category)

**Files:**
- Create: `miniprogram/pages/category/category.js`
- Create: `miniprogram/pages/category/category.wxml`
- Create: `miniprogram/pages/category/category.wxss`

- [ ] **Step 1: 创建 miniprogram/pages/category/category.js**

```javascript
const api = require('../../utils/api');

Page({
  data: {
    cuisines: [],
    activeCuisine: 0,
    dishes: [],
    page: 1,
    totalPages: 1,
    loading: false,
    noMore: false
  },

  onLoad(options) {
    api.get('/cuisines').then(data => {
      this.setData({ cuisines: data });
      if (options.cuisine_id) {
        const idx = data.findIndex(c => c.id == options.cuisine_id);
        if (idx >= 0) this.setData({ activeCuisine: idx });
      }
      this.loadDishes();
    });
  },

  onPullDownRefresh() {
    this.setData({ page: 1, dishes: [], noMore: false });
    this.loadDishes().then(() => wx.stopPullDownRefresh());
  },

  onReachBottom() {
    if (this.data.page < this.data.totalPages && !this.data.loading) {
      this.setData({ page: this.data.page + 1 });
      this.loadDishes();
    }
  },

  onCuisineTap(e) {
    const idx = e.currentTarget.dataset.index;
    this.setData({ activeCuisine: idx, page: 1, dishes: [], noMore: false });
    this.loadDishes();
  },

  loadDishes() {
    this.setData({ loading: true });
    const cuisine = this.data.cuisines[this.data.activeCuisine];
    const params = { page: this.data.page, page_size: 10 };
    if (cuisine) params.cuisine_id = cuisine.id;

    return api.get('/dishes', params).then(data => {
      this.setData({
        dishes: this.data.page === 1 ? data.list : [...this.data.dishes, ...data.list],
        totalPages: data.total_pages,
        loading: false,
        noMore: this.data.page >= data.total_pages
      });
    }).catch(() => {
      this.setData({ loading: false });
    });
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.currentTarget.dataset.id}` });
  }
});
```

- [ ] **Step 2: 创建 miniprogram/pages/category/category.wxml**

```xml
<view class="page">
  <!-- 顶部菜系Tab -->
  <scroll-view class="tabs" scroll-x>
    <view class="tab {{index === activeCuisine ? 'active' : ''}}"
          wx:for="{{cuisines}}" wx:key="id"
          bindtap="onCuisineTap" data-index="{{index}}">
      <text>{{item.name}}</text>
    </view>
  </scroll-view>

  <!-- 菜品列表 -->
  <view class="dish-list">
    <view class="dish-row" wx:for="{{dishes}}" wx:key="id"
          bindtap="onDishTap" data-id="{{item.id}}">
      <image class="dish-thumb" src="{{item.cover_image}}" mode="aspectFill" lazy-load />
      <view class="dish-info">
        <text class="dish-name">{{item.name}}</text>
        <text class="dish-meta">{{item.cuisine_name}} · {{item.province}}</text>
        <text class="dish-meta">⏱ {{item.cooking_time}}分钟 · ⭐ {{item.difficulty}}</text>
        <text class="dish-taste">{{item.taste}}</text>
      </view>
      <view class="dish-counts">
        <text>👁 {{item.view_count}}</text>
        <text>❤️ {{item.fav_count}}</text>
      </view>
    </view>
  </view>

  <!-- 加载状态 -->
  <view class="load-more" wx:if="{{loading}}">加载中...</view>
  <view class="load-more" wx:if="{{noMore && dishes.length > 0}}">— 没有更多了 —</view>
  <view class="empty" wx:if="{{!loading && dishes.length === 0}}">
    <text>该菜系暂无菜谱，敬请期待</text>
  </view>
</view>
```

- [ ] **Step 3: 创建 miniprogram/pages/category/category.wxss**

```css
.page { padding-bottom: 20rpx; }
.tabs {
  white-space: nowrap; padding: 16rpx 24rpx; background: #fff;
  border-bottom: 1rpx solid var(--border); position: sticky; top: 0; z-index: 10;
}
.tab {
  display: inline-block; padding: 10rpx 28rpx; margin-right: 12rpx;
  border-radius: 24rpx; font-size: 26rpx; background: var(--bg-lighter);
  color: var(--primary);
}
.tab.active { background: var(--primary); color: #fff; }

.dish-row {
  display: flex; gap: 16rpx; padding: 20rpx 24rpx; margin: 12rpx 24rpx;
  background: #fff; border-radius: 16rpx; box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.04);
}
.dish-thumb { width: 180rpx; height: 140rpx; border-radius: 12rpx; background: #eee; flex-shrink: 0; }
.dish-info { flex: 1; }
.dish-name { font-size: 30rpx; font-weight: 600; margin-bottom: 6rpx; display: block; }
.dish-meta { font-size: 22rpx; color: var(--text-light); margin-bottom: 2rpx; display: block; }
.dish-taste { font-size: 22rpx; color: var(--primary); }
.dish-counts { display: flex; flex-direction: column; justify-content: center; gap: 6rpx; font-size: 20rpx; color: var(--text-light); }

.load-more { text-align: center; padding: 20rpx; color: var(--text-light); font-size: 24rpx; }
.empty { text-align: center; padding: 100rpx 0; color: var(--text-light); }
```

---

### Task 17: 搜索页 (search)

**Files:**
- Create: `miniprogram/pages/search/search.js`
- Create: `miniprogram/pages/search/search.wxml`
- Create: `miniprogram/pages/search/search.wxss`

- [ ] **Step 1: 创建 miniprogram/pages/search/search.js**

```javascript
const api = require('../../utils/api');

Page({
  data: {
    keyword: '',
    hotTags: [],
    results: [],
    searched: false,
    page: 1,
    totalPages: 1,
    loading: false
  },

  onLoad() {
    api.get('/search/hot-tags').then(data => this.setData({ hotTags: data }));
  },

  onInput(e) {
    this.setData({ keyword: e.detail.value });
  },

  onSearch() {
    const q = this.data.keyword.trim();
    if (!q) return;
    this.setData({ page: 1, results: [], searched: true });
    this.doSearch();
  },

  onTagTap(e) {
    const tag = e.currentTarget.dataset.tag;
    this.setData({ keyword: tag.name, page: 1, results: [], searched: true });
    this.doSearch();
  },

  onReachBottom() {
    if (this.data.page < this.data.totalPages && !this.data.loading) {
      this.setData({ page: this.data.page + 1 });
      this.doSearch();
    }
  },

  doSearch() {
    this.setData({ loading: true });
    api.get('/search', {
      q: this.data.keyword.trim(),
      page: this.data.page,
      page_size: 10
    }).then(data => {
      this.setData({
        results: this.data.page === 1 ? data.list : [...this.data.results, ...data.list],
        totalPages: Math.ceil(data.total / 10),
        loading: false
      });
    }).catch(() => this.setData({ loading: false }));
  },

  onDishTap(e) {
    wx.navigateTo({ url: `/pages/detail/detail?id=${e.currentTarget.dataset.id}` });
  }
});
```

- [ ] **Step 2: 创建 miniprogram/pages/search/search.wxml**

```xml
<view class="page">
  <view class="search-header">
    <view class="search-input-wrap">
      <text class="search-icon">🔍</text>
      <input class="search-input" placeholder="搜菜名、省份、菜系..."
             value="{{keyword}}" bindinput="onInput" bindconfirm="onSearch" focus />
    </view>
    <button class="search-btn" bindtap="onSearch">搜索</button>
  </view>

  <!-- 热门搜索标签 -->
  <view class="hot-tags" wx:if="{{!searched}}">
    <text class="section-title">🔥 热门搜索</text>
    <view class="tag-grid">
      <text class="tag" wx:for="{{hotTags}}" wx:key="name"
            bindtap="onTagTap" data-tag="{{item}}">{{item.name}}</text>
    </view>
  </view>

  <!-- 搜索结果 -->
  <view class="results" wx:if="{{searched}}">
    <text class="result-count">找到 {{results.length}} 个结果</text>
    <view class="dish-row" wx:for="{{results}}" wx:key="id"
          bindtap="onDishTap" data-id="{{item.id}}">
      <image class="dish-thumb" src="{{item.cover_image}}" mode="aspectFill" lazy-load />
      <view class="dish-info">
        <text class="dish-name">{{item.name}}</text>
        <text class="dish-meta">{{item.cuisine_name}} · {{item.province}}</text>
        <text class="dish-meta">⏱ {{item.cooking_time}}分钟 · ⭐ {{item.difficulty}}</text>
      </view>
    </view>
    <view class="load-more" wx:if="{{loading}}">加载中...</view>
    <view class="empty" wx:if="{{!loading && results.length === 0}}">
      <text>未找到相关菜谱</text>
    </view>
  </view>
</view>
```

- [ ] **Step 3: 创建 miniprogram/pages/search/search.wxss**

```css
.search-header {
  display: flex; align-items: center; gap: 16rpx;
  padding: 16rpx 24rpx; background: #fff;
}
.search-input-wrap {
  flex: 1; display: flex; align-items: center;
  background: var(--bg-light); border-radius: 40rpx; padding: 12rpx 24rpx;
}
.search-icon { margin-right: 12rpx; font-size: 28rpx; }
.search-input { flex: 1; font-size: 28rpx; }
.search-btn {
  background: var(--primary); color: #fff; border: none;
  border-radius: 40rpx; padding: 12rpx 32rpx; font-size: 28rpx;
}
.hot-tags { padding: 24rpx; }
.tag-grid { display: flex; flex-wrap: wrap; gap: 16rpx; }
.tag {
  padding: 12rpx 24rpx; background: var(--bg-light); border-radius: 24rpx;
  font-size: 24rpx; color: var(--text);
}
.result-count { display: block; padding: 16rpx 24rpx; font-size: 24rpx; color: var(--text-light); }

.dish-row {
  display: flex; gap: 16rpx; padding: 20rpx 24rpx; margin: 12rpx 24rpx;
  background: #fff; border-radius: 16rpx; box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.04);
}
.dish-thumb { width: 180rpx; height: 140rpx; border-radius: 12rpx; background: #eee; flex-shrink: 0; }
.dish-info { flex: 1; }
.dish-name { font-size: 30rpx; font-weight: 600; margin-bottom: 6rpx; display: block; }
.dish-meta { font-size: 22rpx; color: var(--text-light); margin-bottom: 2rpx; display: block; }
.load-more { text-align: center; padding: 20rpx; color: var(--text-light); font-size: 24rpx; }
.empty { text-align: center; padding: 100rpx 0; color: var(--text-light); }
```

---

### Task 18: 详情页 (detail)

**Files:**
- Create: `miniprogram/pages/detail/detail.js`
- Create: `miniprogram/pages/detail/detail.wxml`
- Create: `miniprogram/pages/detail/detail.wxss`

- [ ] **Step 1: 创建 miniprogram/pages/detail/detail.js**

```javascript
const api = require('../../utils/api');
const app = getApp();

Page({
  data: {
    dish: null,
    isFavorited: false
  },

  onLoad(options) {
    this.dishId = options.id;
    this.loadDetail();
    this.recordHistory();
  },

  loadDetail() {
    api.get(`/dishes/${this.dishId}`).then(data => {
      this.setData({ dish: data, isFavorited: data.is_favorited });
    }).catch(() => {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  recordHistory() {
    if (app.globalData.isLogin) {
      api.post(`/history/${this.dishId}`).catch(() => {});
    }
  },

  onToggleFavorite() {
    if (!app.globalData.isLogin) {
      wx.showToast({ title: '请先登录', icon: 'none' });
      return;
    }
    api.post(`/favorites/${this.dishId}`).then(data => {
      this.setData({ isFavorited: data.is_favorited });
      wx.showToast({ title: data.is_favorited ? '已收藏' : '已取消', icon: 'none' });
    }).catch(err => {
      wx.showToast({ title: err.message, icon: 'none' });
    });
  },

  onShare() {
    // 微信分享触发此方法
  },

  onShareAppMessage() {
    const dish = this.data.dish;
    return {
      title: `${dish.name} - 全国特色菜`,
      path: `/pages/detail/detail?id=${this.dishId}`,
      imageUrl: dish.cover_image || ''
    };
  }
});
```

- [ ] **Step 2: 创建 miniprogram/pages/detail/detail.wxml**

```xml
<view class="page" wx:if="{{dish}}">
  <!-- 封面图区域 -->
  <view class="cover-section">
    <image class="cover-img" src="{{dish.cover_image}}" mode="aspectFill" />
    <view class="cover-overlay">
      <text class="cuisine-tag">{{dish.cuisine_name}} · {{dish.province}}</text>
      <text class="cover-name">{{dish.name}}</text>
      <view class="cover-meta">
        <text>⏱ {{dish.cooking_time}}分钟</text>
        <text>⭐ {{dish.difficulty}}</text>
        <text>🌶️ {{dish.taste}}</text>
      </view>
    </view>
  </view>

  <!-- 食材清单 -->
  <view class="card">
    <text class="section-title">📋 食材清单</text>
    <view class="ingredient-section" wx:for="{{['主料','辅料','调料']}}" wx:key="*this" wx:for-item="typeName">
      <text class="ingredient-type">{{typeName}}</text>
      <view class="ingredient-grid">
        <block wx:for="{{dish.ingredients}}" wx:for-item="ing" wx:key="id">
          <view class="ingredient-item" wx:if="{{ing.type === typeName}}">
            <text class="ing-name">{{ing.name}}</text>
            <text class="ing-amount">{{ing.amount}}</text>
          </view>
        </block>
      </view>
    </view>
  </view>

  <!-- 烹饪步骤 -->
  <view class="card">
    <text class="section-title">👨‍🍳 烹饪步骤</text>
    <view class="step-item" wx:for="{{dish.steps}}" wx:key="id">
      <view class="step-number">{{item.step_number}}</view>
      <view class="step-content">
        <text>{{item.content}}</text>
        <image class="step-img" src="{{item.image}}" mode="aspectFill"
               wx:if="{{item.image}}" />
      </view>
    </view>
  </view>

  <!-- 小贴士 -->
  <view class="card tips-card" wx:if="{{dish.tips}}">
    <text class="section-title">💡 烹饪小贴士</text>
    <text class="tips-text">{{dish.tips}}</text>
  </view>

  <!-- 底部操作栏 -->
  <view class="bottom-bar">
    <view class="bar-action {{isFavorited ? 'active' : ''}}" bindtap="onToggleFavorite">
      <text>{{isFavorited ? '❤️' : '🤍'}}</text>
      <text>收藏</text>
    </view>
    <view class="bar-action">
      <text>👍</text>
      <text>点赞 {{dish.like_count}}</text>
    </view>
    <button class="bar-action share-btn" open-type="share">
      <text>📤</text>
      <text>分享</text>
    </button>
  </view>
</view>
```

- [ ] **Step 3: 创建 miniprogram/pages/detail/detail.wxss**

```css
.cover-section { position: relative; height: 480rpx; }
.cover-img { width: 100%; height: 100%; background: #eee; }
.cover-overlay {
  position: absolute; bottom: 0; left: 0; right: 0;
  padding: 40rpx 32rpx; background: linear-gradient(transparent, rgba(0,0,0,0.7));
  color: #fff;
}
.cuisine-tag { font-size: 22rpx; opacity: 0.9; margin-bottom: 8rpx; display: block; }
.cover-name { font-size: 42rpx; font-weight: bold; margin-bottom: 8rpx; display: block; }
.cover-meta { display: flex; gap: 24rpx; font-size: 22rpx; opacity: 0.9; }

.ingredient-type {
  font-size: 26rpx; font-weight: 600; color: var(--primary);
  margin: 12rpx 0 8rpx; display: block;
}
.ingredient-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8rpx; }
.ingredient-item {
  display: flex; justify-content: space-between; padding: 8rpx 16rpx;
  background: var(--bg-light); border-radius: 8rpx; font-size: 24rpx;
}
.ing-amount { color: var(--text-light); }

.step-item { display: flex; gap: 16rpx; margin-bottom: 24rpx; }
.step-number {
  width: 48rpx; height: 48rpx; line-height: 48rpx; text-align: center;
  background: var(--primary); color: #fff; border-radius: 50%;
  font-size: 24rpx; flex-shrink: 0;
}
.step-content { flex: 1; font-size: 28rpx; line-height: 1.7; }
.step-img { width: 100%; height: 300rpx; border-radius: 12rpx; margin-top: 12rpx; background: #eee; }

.tips-card { background: #FFF9E6; }
.tips-text { font-size: 26rpx; line-height: 1.7; color: #996600; }

.bottom-bar {
  position: fixed; bottom: 0; left: 0; right: 0; display: flex;
  background: #fff; border-top: 1rpx solid var(--border); padding: 12rpx 0;
  padding-bottom: calc(12rpx + env(safe-area-inset-bottom));
}
.bar-action {
  flex: 1; text-align: center; font-size: 22rpx; color: var(--text);
}
.bar-action.active { color: #e74c3c; }
.share-btn { background: none; border: none; padding: 0; margin: 0; line-height: 1.5; }
.share-btn::after { border: none; }
```

---

### Task 19: 个人中心 (profile)

**Files:**
- Create: `miniprogram/pages/profile/profile.js`
- Create: `miniprogram/pages/profile/profile.wxml`
- Create: `miniprogram/pages/profile/profile.wxss`

- [ ] **Step 1: 创建 miniprogram/pages/profile/profile.js**

```javascript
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
      console.log('登录失败', err);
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

  onNavTo(e) {
    const page = e.currentTarget.dataset.page;
    if (!app.globalData.isLogin) {
      wx.showToast({ title: '请先登录', icon: 'none' });
      return;
    }
    wx.navigateTo({ url: `/pages/${page}/${page}` });
  }
});
```

- [ ] **Step 2: 创建 miniprogram/pages/profile/profile.wxml**

```xml
<view class="page">
  <!-- 用户信息区域 -->
  <view class="user-card card">
    <block wx:if="{{isLogin}}">
      <image class="avatar" src="{{userInfo.avatar}}" mode="aspectFill" />
      <text class="nickname">{{userInfo.nickname}}</text>
      <button class="logout-btn" bindtap="onLogout">退出登录</button>
    </block>
    <block wx:else>
      <image class="avatar" src="/images/default-avatar.png" mode="aspectFill" />
      <text class="nickname">未登录</text>
      <button class="login-btn" bindtap="onLogin">微信授权登录</button>
    </block>
  </view>

  <!-- 数据统计 -->
  <view class="stats card" wx:if="{{isLogin}}">
    <view class="stat-item">
      <text class="stat-num">{{favoritesCount}}</text>
      <text class="stat-label">收藏</text>
    </view>
    <view class="stat-item">
      <text class="stat-num">{{historyCount}}</text>
      <text class="stat-label">浏览历史</text>
    </view>
  </view>

  <!-- 功能列表 -->
  <view class="menu-list card">
    <view class="menu-item" bindtap="onNavTo" data-page="favorites">
      <text>❤️ 我的收藏</text>
      <text class="arrow">></text>
    </view>
    <view class="menu-item" bindtap="onNavTo" data-page="history">
      <text>🕐 浏览历史</text>
      <text class="arrow">></text>
    </view>
    <view class="menu-item">
      <text>📝 关于我们</text>
      <text class="arrow">></text>
    </view>
  </view>
</view>
```

- [ ] **Step 3: 创建 miniprogram/pages/profile/profile.wxss**

```css
.user-card { text-align: center; padding: 48rpx 24rpx; }
.avatar { width: 120rpx; height: 120rpx; border-radius: 50%; background: #eee; margin-bottom: 16rpx; }
.nickname { font-size: 32rpx; font-weight: 600; margin-bottom: 16rpx; display: block; }
.login-btn {
  background: var(--primary); color: #fff; border: none;
  border-radius: 40rpx; padding: 12rpx 48rpx; font-size: 28rpx;
}
.logout-btn {
  background: #f5f5f5; color: var(--text-light); border: none;
  border-radius: 40rpx; padding: 12rpx 48rpx; font-size: 24rpx;
}
.stats { display: flex; }
.stat-item { flex: 1; text-align: center; }
.stat-num { font-size: 40rpx; font-weight: bold; color: var(--primary); display: block; }
.stat-label { font-size: 24rpx; color: var(--text-light); }
.menu-item {
  display: flex; justify-content: space-between; align-items: center;
  padding: 24rpx 0; border-bottom: 1rpx solid var(--border); font-size: 28rpx;
}
.menu-item:last-child { border-bottom: none; }
.arrow { color: #ccc; }
```

---

## Phase 5: 最终集成

### Task 20: 静态文件 + 最终配置

**Files:**
- Create: `static/uploads/.gitkeep`
- Update: `config.py` (添加静态文件相关配置)

- [ ] **Step 1: 创建上传目录**

```bash
mkdir -p static/uploads
touch static/uploads/.gitkeep
```

- [ ] **Step 2: 更新 config.py 添加 static 目录配置**

在 Config 类中添加：
```python
# 确保上传目录存在
@staticmethod
def init_app(app):
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
```

- [ ] **Step 3: 更新 app.py 确保上传目录和静态文件可访问**

```python
from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from models import init_app
from api import api_bp
from admin import admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)
    init_app(app)
    Config.init_app(app)

    @app.route('/static/uploads/<filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
```

---

### Task 21: 验证 + 启动

- [ ] **Step 1: 确认数据库已创建并初始化**

```bash
python data/seed_data.py
```

- [ ] **Step 2: 启动 Flask 服务器**

```bash
python app.py
```
Expected: 服务器在 http://localhost:5000 启动

- [ ] **Step 3: 验证 API 接口**

```bash
curl http://localhost:5000/api/v1/cuisines
curl http://localhost:5000/api/v1/dishes/recommend
curl http://localhost:5000/api/v1/search/hot-tags
```

- [ ] **Step 4: 验证管理后台**

打开浏览器访问 `http://localhost:5000/admin/login`，使用 `admin / admin123` 登录

- [ ] **Step 5: 微信小程序端**

1. 用微信开发者工具打开 `miniprogram/` 目录
2. 在 `project.config.json` 中填入你的 AppID
3. 预览/真机调试
