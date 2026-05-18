import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:123456@localhost:3306/recipe_app?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WECHAT_APPID = os.environ.get('WECHAT_APPID', 'your-appid')
    WECHAT_SECRET = os.environ.get('WECHAT_SECRET', 'your-secret')
    JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key')
    JWT_EXPIRATION_HOURS = 72
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    @staticmethod
    def init_app(app):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
