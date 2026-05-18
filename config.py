import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))


def _require(key, default=None):
    """获取配置，优先环境变量，可选是否必须"""
    val = os.environ.get(key, default)
    if val is None:
        raise RuntimeError(f'缺少必要配置: {key}，请在 .env 文件中设置')
    return val


class Config:
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-change-me')

    # 数据库
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:123456@localhost:3306/recipe_app?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_recycle': 3600,
        'pool_size': 10,
        'max_overflow': 20,
    }

    # Redis 缓存
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_DEFAULT_TTL = int(os.environ.get('CACHE_TTL', '300'))  # 默认5分钟

    # AI 服务（Kimi API - 免费注册 https://platform.moonshot.cn）
    KIMI_API_KEY = os.environ.get('KIMI_API_KEY', '')

    # 微信小程序
    WECHAT_APPID = os.environ.get('WECHAT_APPID', 'your-appid')
    WECHAT_SECRET = os.environ.get('WECHAT_SECRET', 'your-secret')

    # JWT
    JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-change-me')
    JWT_EXPIRATION_HOURS = int(os.environ.get('JWT_EXPIRATION_HOURS', '72'))

    # 文件上传
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # Admin 会话安全
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_SECURE', 'false').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    @staticmethod
    def init_app(app):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        # 配置日志
        if not app.debug:
            import logging
            from logging.handlers import RotatingFileHandler
            log_dir = os.path.join(BASE_DIR, 'logs')
            os.makedirs(log_dir, exist_ok=True)
            handler = RotatingFileHandler(
                os.path.join(log_dir, 'app.log'),
                maxBytes=10 * 1024 * 1024, backupCount=5
            )
            handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s [%(name)s] %(message)s'
            ))
            handler.setLevel(logging.WARNING)
            app.logger.addHandler(handler)
