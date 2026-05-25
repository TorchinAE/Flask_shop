from shop_app.forms import ProductForm, UserForLogin

def test_product_form_valid(app):
    """Тест валидной формы товара"""
    with app.test_request_context():
        form = ProductForm(data={
            'title': 'Тест',
            'text': 'Описание',
            'price': '100.00',
            'order': '1'
        })
        assert form.validate() == True

def test_product_form_invalid_price(app):
    """Тест невалидной цены"""
    with app.test_request_context():
        form = ProductForm(data={
            'title': 'Тест',
            'price': '-100'  # Отрицательная цена
        })
        assert form.validate() == False
        assert 'price' in form.errors

def test_product_form_required_fields(app):
    """Тест обязательных полей"""
    with app.test_request_context():
        form = ProductForm(data={})
        assert form.validate() == False
        assert 'title' in form.errors

def test_login_form_valid(app):
    """Тест формы входа"""
    with app.test_request_context():
        form = UserForLogin(data={
            'email': 'test@example.com',
            'password': 'password123'
        })
        assert form.validate() == True