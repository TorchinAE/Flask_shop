import os


def str_to_bool(value):
    if value is None:
        return False
    return str(value).lower() in ["true", "1", "yes", "on"]


class Config(object):
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URI")
    SECRET_KEY = os.getenv("SECRET_KEY")
    FLASK_DEBUG = os.getenv("FLASK_DEBUG")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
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


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False