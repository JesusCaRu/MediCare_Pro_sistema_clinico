from flask import Flask
from flask_mysqldb import MySQL
from .config import Config
import os

mysql = MySQL()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # FIX UTF8
    app.config['MYSQL_CHARSET'] = 'utf8mb4'

    mysql.init_app(app)

    # Crear carpetas si no existen
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['EXPORT_FOLDER'], exist_ok=True)

    # Registrar blueprints
    from .auth.routes import auth_bp
    from .admin.routes import admin_bp
    from .pacientes.routes import pacientes_bp
    from .citas.routes import citas_bp
    from .exportar.routes import exportar_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(pacientes_bp, url_prefix='/pacientes')
    app.register_blueprint(citas_bp, url_prefix='/citas')
    app.register_blueprint(exportar_bp, url_prefix='/exportar')

    return app