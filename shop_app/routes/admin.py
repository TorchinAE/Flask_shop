import os

from flask import current_app, redirect, url_for, render_template, flash
from flask.sansio.blueprints import Blueprint
from flask_login import current_user, login_required
from werkzeug.datastructures import FileStorage

from shop_app import Product
from shop_app.decorators import user_is_admin
from shop_app.forms import ProductForm
from shop_app.helpers import change_order_number, generate_unique_filename

from .. import db

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin/")
@login_required
@user_is_admin
def admin_view():
    products = Product.query.order_by(Product.order.asc()).all()
    return render_template(
        "admin.html", products=products, name_items="Все товары Админ панель"
    )


@admin_bp.route("/admin/edit/<int:id_prod>", methods=["GET", "POST"])
@user_is_admin
def admin_edit_view(id_prod):
    product = Product.query.get_or_404(id_prod)
    form = ProductForm(obj=product)
    if form.validate_on_submit():
        picture_filename = product.picture

        if form.picture.data and isinstance(form.picture.data, FileStorage):
            file = form.picture.data

            if file.filename:
                filename = generate_unique_filename(file.filename)
                save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                file.save(save_path)
                picture_filename = f"uploads/products/{filename}"

                if product.picture:
                    old_path = os.path.join("static", product.picture)
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                            current_app.logger.info(
                                f"Удалено старое фото: {product.picture} админом ({current_user.id}) {current_user.name}"
                            )
                        except Exception as e:
                            current_app.logger.warning(
                                f"Не удалось удалить {product.picture}: {e}"
                            )

        product.title = form.title.data
        product.text = form.text.data
        product.price = form.price.data
        product.is_active = form.is_active.data
        product.picture = picture_filename

        if product.order != form.order.data:
            change_order_number(product.id, form.order.data)
        else:
            db.session.commit()

        flash(f'Товар "{product.title}" обновлён!', "success")
        current_app.logger.info(
            f'Товар "{product.title}" обновлён админом ({current_user.id}) {current_user.name}'
        )
        return redirect(url_for("admin_view"))

    return render_template("product_add.html", form=form, product=product, editing=True)


@admin_bp.route("/admin/toggle-active/<int:id_prod>", methods=["POST"])
@user_is_admin
def admin_toggle_active(id_prod):
    product = Product.query.get_or_404(id_prod)
    product.is_active = not product.is_active
    db.session.commit()
    current_app.logger.info(
        f'Статус товара "{product.title}" изменён на {product.is_active} админом ({current_user.id}) {current_user.name}'
    )
    return redirect(url_for("admin_view"))


@admin_bp.route("/admin/delete/<int:id_prod>", methods=["POST"])
@user_is_admin
def admin_delete_view(id_prod):
    product = Product.query.get_or_404(id_prod)
    product_title = product.title
    db.session.delete(product)
    db.session.commit()
    flash(f'Товар "{product_title}" удален!', "success")
    current_app.logger.info(
        f'Товар "{product_title}" удален админом ({current_user.id}) {current_user.name}'
    )
    return redirect(url_for("admin_view"))
