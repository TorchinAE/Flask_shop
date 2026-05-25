import io
from shop_app.models import Product

def test_index_view(client):
    """Главная страница"""
    response = client.get('/')
    assert response.status_code == 200

def test_product_detail(client, sample_product):
    """Страница товара"""
    response = client.get(f'/products/{sample_product.id}')
    assert response.status_code == 200
    assert sample_product.title.encode() in response.data

def test_add_product(auth_client):
    """Добавление товара"""
    data = {
        'title': 'Новый товар',
        'text': 'Описание',
        'price': '1500.00',
        'is_active': 'y',
        'order': '1'
    }
    response = auth_client.post('/product/add', data=data, follow_redirects=True)
    assert response.status_code == 200
    assert Product.query.filter_by(title='Новый товар').first() is not None

def test_add_product_with_image(auth_client):
    """Добавление товара с изображением"""
    data = {
        'title': 'Товар с фото',
        'price': '1000',
        'picture': (io.BytesIO(b'fake image'), 'test.jpg')
    }
    response = auth_client.post(
        '/product/add',
        data=data,
        content_type='multipart/form-data',
        follow_redirects=True
    )
    assert response.status_code == 200

def test_toggle_active(auth_client, sample_product):
    """Переключение видимости"""
    initial = sample_product.is_active
    response = auth_client.post(
        f'/admin/toggle-active/{sample_product.id}',
        follow_redirects=True
    )
    assert response.status_code == 200
    updated = Product.query.get(sample_product.id)
    assert updated.is_active != initial