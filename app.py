from flask import Flask, send_from_directory, send_file, jsonify, request, render_template
from werkzeug.utils import safe_join
import os
from flask_cors import CORS
from config import Config
from models import init_app
from api import api_bp
from admin import admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    CORS(app)
    init_app(app)
    Config.init_app(app)

    # 预热 AI 菜谱搜索索引（后台线程，不阻塞启动）
    import threading
    def _warm():
        try:
            from services.ai_service import init_recipe_index
            init_recipe_index()
            app.logger.info('[启动] AI 搜索索引已预热')
        except Exception:
            pass
    threading.Thread(target=_warm, daemon=True).start()

    @app.route('/static/uploads/<filename>')
    def uploaded_file(filename):
        filepath = safe_join(app.config['UPLOAD_FOLDER'], filename)
        if filepath is None or not os.path.isfile(filepath):
            return 'File not found', 404
        return send_file(filepath)

    @app.route('/')
    def web_index():
        return render_template('web.html')

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith('/api/'):
            return jsonify({'code': 404, 'msg': '接口不存在'}), 404
        return e

    @app.errorhandler(500)
    def server_error(e):
        if request.path.startswith('/api/'):
            return jsonify({'code': 500, 'msg': '服务器内部错误'}), 500
        return e

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=False, ssl_context=('tools/cert.pem', 'tools/key.pem'))
