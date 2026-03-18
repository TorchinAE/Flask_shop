import os

from dotenv import load_dotenv
from flask import Flask
from flask_mail import Mail
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

from settings import Config

load_dotenv()
csrf = CSRFProtect()
basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
login_manager = LoginManager()
db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
app = Flask(
    __name__,
    template_folder=os.path.join(basedir, "templates"),
    static_folder=os.path.join(basedir, "static"),
)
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

from .models import User, Product, Cart, Favorite
from .cli_commands import import_products
from . import cli_commands, error_handlers, views




