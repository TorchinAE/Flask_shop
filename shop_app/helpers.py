import uuid

from . import db
from .models import Product


def generate_unique_filename(filename):
    """Генерирует уникальное имя файла"""
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else "jpg"
    return f"{uuid.uuid4().hex}.{ext}"


def change_order_number(product_id: int, new_order: int):
    product = Product.query.get_or_404(product_id)
    old_order = product.order

    if old_order == new_order:
        return

    if new_order < old_order:
        Product.query.filter(
            Product.id != product_id,
            Product.order >= new_order,
            Product.order < old_order,
        ).update({Product.order: Product.order + 1}, synchronize_session=False)
    else:
        Product.query.filter(
            Product.id != product_id,
            Product.order > old_order,
            Product.order <= new_order,
        ).update({Product.order: Product.order - 1}, synchronize_session=False)

    product.order = new_order
    db.session.commit()
