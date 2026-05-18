from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

from models.cuisine import Cuisine
from models.dish import Dish
from models.ingredient import Ingredient
from models.ingredient_library import IngredientLibrary
from models.step import Step
from models.user import User
from models.favorite import Favorite
from models.browse_history import BrowseHistory
from models.admin_user import AdminUser


def init_app(app):
    db.init_app(app)
    migrate.init_app(app, db)
    try:
        with app.app_context():
            db.create_all()
    except Exception as e:
        print(f'[WARNING] 数据库连接失败，表未自动创建: {e}')
        print('请先创建数据库: CREATE DATABASE recipe_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
        print('然后运行: python data/seed_data.py')
