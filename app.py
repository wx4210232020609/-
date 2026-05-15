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
