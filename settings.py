import os


def str_to_bool(value):
    if value is None:
        return False
    return str(value).lower() in ["true", "1", "yes", "on"]


class Config(object):
    DB_USER = os.getenv("DB_USER", "shop_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "shop_password")
    DB_HOST = os.getenv("DB_HOST", "db")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "shop_db")
    FLASK_DEBUG = os.getenv("FLASK_DEBUG")
    SQLALCHEMY_DATABASE_URI = (
        f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY")

    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))
    basedir = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(basedir, "static", "uploads", "products")
    PAGINATION = 9
    MAIL_SERVER = os.getenv("MAIL_SERVER")
    MAIL_PORT = os.getenv("MAIL_PORT")
    MAIL_USE_TLS = str_to_bool(os.getenv("MAIL_USE_TLS", "true"))
    MAIL_USE_SSL = str_to_bool(os.getenv("MAIL_USE_SSL", "false"))
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER")
    CONTACTS = """Ивановская область, г.Родники, Малышевский пр., 3
    
    Координаты: 57.092275, 41.739097
    
    Телефон: 8-999-123-45-67
    
    Время работы:
    пн - пт : 08:00 - 17:00
    сб    :  08:00 - 13:00
    вск    :  выходной"""


class DevConfig(Config):
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, "instance", "db.sqlite3")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"
    WTF_CSRF_ENABLED = True


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
