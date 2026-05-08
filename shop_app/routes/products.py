import os

from flask import (
    Blueprint,
    render_template,
    request,
    current_app,
    flash,
    redirect,
    url_for,
)
from flask_login import login_required, current_user

from shop_app import Product
from shop_app.decorators import user_is_admin
from shop_app.forms import ProductForm
from shop_app.helpers import generate_unique_filename
from .. import db

product_bp = Blueprint("product", __name__)


@product_bp.route("/products/<int:product_id>")
def product_detail_view(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


@product_bp.route("/product/add", methods=["GET", "POST"])
@login_required
@user_is_admin
def add_product():
    form = ProductForm()
    if request.method == "GET" and not form.order.data:
        form.order.data = Product.query.count() + 1

    if form.validate_on_submit():
        if form.picture.data:
            file = form.picture.data
            filename = generate_unique_filename(file.filename)
            save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            file.save(save_path)
            picture_filename = f"uploads/products/{filename}"
        else:
            picture_filename = None

        product = Product(
            title=form.title.data,
            text=form.text.data,
            picture=picture_filename,
            price=form.price.data,
            is_active=form.is_active.data,
            added_by=current_user.id,
            order=form.order.data,
        )

        products = (
            Product.query.filter(Product.order > form.order.data)
            .order_by(Product.order)
            .all()
        )
        for prod in products:
            prod.order += 1

        db.session.add(product)
        db.session.commit()

        flash(f'Товар "{product.title}" добавлен!', "success")
        current_app.logger.info(f'Товар "{product.title}" добавлен {current_user.id}')
        return redirect(url_for("index_view"))

    return render_template("product_add.html", form=form, name_items="Новый товар")
