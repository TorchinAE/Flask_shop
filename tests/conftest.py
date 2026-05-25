import pytest
import os
from shop_app import create_app
from shop_app.models import db, User, Product


@pytest.fixture(scope='session')
def app():
    """Создаёт тестовое приложение"""
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key',
        'UPLOAD_FOLDER': '/tmp/test_uploads',
        'MAIL_SUPPRESS_SEND': True,
    })

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    """Тестовый клиент"""
    return app.test_client()


@pytest.fixture
def auth_client(client, app):
    """Авторизованный клиент (админ)"""
    with app.app_context():
        user = User.query.filter_by(email='admin@test.com').first()
        if not user:
            user = User(email='admin@test.com', password='password123', is_admin=True)
            user.set_password('password123')
            db.session.add(user)
            db.session.commit()

        with client.session_transaction() as sess:
            sess['_user_id'] = str(user.id)
            sess['_fresh'] = True

    return client


@pytest.fixture
def sample_product(app):
    """Тестовый товар"""
    with app.app_context():
        product = Product(
            title='Тестовый товар',
            text='Описание',
            price=1000.00,
            is_active=True,
            order=1
        )
        db.session.add(product)
        db.session.commit()
        return product