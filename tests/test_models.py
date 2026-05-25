from sqlalchemy.testing import db

from shop_app.models import Product, User

def test_product_creation(sample_product):
    """Тест создания товара"""
    assert sample_product.title == 'Тестовый товар'
    assert sample_product.price == 1000.00
    assert sample_product.is_active == True

def test_product_repr(sample_product):
    """Тест строкового представления"""
    assert 'Тестовый товар' in repr(sample_product)

def test_user_password_hashing(app):
    """Тест хеширования пароля"""
    with app.app_context():
        user = User(email='test@example.com')
        user.set_password('mypassword')
        assert user.check_password('mypassword') == True
        assert user.check_password('wrongpassword') == False

def test_product_order_default(app):
    """Тест значения order по умолчанию"""
    with app.app_context():
        product = Product(title='Test', price=100)
        db.session.add(product)
        db.session.commit()
        assert product.order is not None