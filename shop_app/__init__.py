import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv
from flask import Flask
from flask_mail import Mail
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


import sys
from settings import Config,DevConfig


load_dotenv()
csrf = CSRFProtect()
basedir = Path(__file__).resolve().parent.parent
instance_dir = basedir / "instance"
instance_dir.mkdir(parents=True, exist_ok=True)
login_manager = LoginManager()
db = SQLAlchemy()
migrate = Migrate()
mail = Mail()

app = Flask(
    __name__,
    template_folder=basedir / "templates",
    static_folder=basedir / "static",
)


# Если приложение запущено не в контейнере, используем DevConfig (SQLite)
if os.environ.get("FLASK_ENV") == "development" or ("pytest" not in sys.modules and os.environ.get("DOCKER") != "1"):
    app.config.from_object(DevConfig)
    db_path = os.path.join(basedir, "instance", "db.sqlite3")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    if not os.path.exists(db_path):
        open(db_path, "a").close()
else:
    app.config.from_object(Config)
login_manager.init_app(app)
login_manager.login_view = "login_view"
login_manager.login_message = "Пожалуйста, войдите для доступа к этой странице"
login_manager.login_message_category = "warning"

db.init_app(app)
migrate.init_app(app, db)
csrf.init_app(app)
mail.init_app(app)


os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

if not os.path.exists("logs"):
    os.mkdir("logs")

file_handler = RotatingFileHandler(
    "logs/shop_app.log",
    maxBytes=10240,  # 10 KB
    backupCount=10,  # 10 файлов
    encoding="utf-8",
)
file_handler.setFormatter(
    logging.Formatter(
        "%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]"
    )
)
file_handler.setLevel(logging.INFO)
app.logger.addHandler(file_handler)

from .models import User, Product, Cart, Favorite
from .cli_commands import import_products, insert_order, create_csv
from . import cli_commands, error_handlers, views
from .routes.auth import auth_bp
from .routes.admin import admin_bp
from .routes.user import user_bp
from .routes.cart import cart_bp
from .routes.products import product_bp

app.cli.add_command(insert_order)
app.cli.add_command(import_products)
app.cli.add_command(create_csv)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)
app.register_blueprint(cart_bp)
app.register_blueprint(product_bp)

app.wsgi_app = ProxyFix(
    app.wsgi_app,
    x_for=1,
    x_proto=1,
    x_host=1,
    x_prefix=1,
)
