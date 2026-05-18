"""生产环境 WSGI 入口
使用方式:
    gunicorn wsgi:app -w 4 -b 0.0.0.0:5000
开发环境请直接运行 python app.py
"""
from app import create_app

app = create_app()
