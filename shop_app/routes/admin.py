import os
import hmac
from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user
from werkzeug.datastructures import FileStorage

from shop_app import Product, User
from shop_app.decorators import user_is_admin
from shop_app.forms import ProductForm, UserForLogin
from shop_app.helpers import change_order_number, generate_unique_filename

from .. import db

admin_bp = Blueprint("admin", __name__)


def _get_admin_env_credentials():
    # Admin access is intentionally configured only through local/server .env.
    return {
        "email": os.getenv("ADMIN_USER_MAIL", "").strip(),
        "password": os.getenv("ADMIN_USER_PASSWORD", ""),
        "name": os.getenv("ADMIN_USER_NAME", "name").strip() or "name",
    }


def _login_env_admin(email: str, password: str) -> bool:
    # Direct /admin login creates or refreshes the admin user from .env values.
    credentials = _get_admin_env_credentials()
    expected_email = credentials["email"]
    expected_password = credentials["password"]

    if not expected_email or not expected_password:
        current_app.logger.warning("ADMIN_USER_MAIL or ADMIN_USER_PASSWORD is not set")
        return False

    if not hmac.compare_digest(email.strip(), expected_email):
        return False

    if not hmac.compare_digest(password, expected_password):
        return False

    admin_user = User.query.filter_by(email=expected_email).first()
    if not admin_user:
        admin_user = User(
            name=credentials["name"],
            email=expected_email,
            is_admin=True,
        )
        admin_user.set_password(expected_password)
        db.session.add(admin_user)
    else:
        admin_user.name = credentials["name"]
        admin_user.is_admin = True
        admin_user.set_password(expected_password)

    db.session.commit()
    login_user(admin_user)
    return True


@admin_bp.route("/admin/login/", methods=["GET", "POST"])
def admin_login_view():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin.admin_view"))

    form = UserForLogin()
    if form.validate_on_submit():
        if _login_env_admin(form.email.data, form.password.data):
            flash("Вход в админку выполнен", "success")
            return redirect(url_for("admin.admin_view"))

        flash("Неверные данные администратора или не заполнен .env", "danger")
        current_app.logger.warning("Неудачная попытка входа в админку")

    return render_template(
        "login.html",
        form=form,
        auth_eyebrow="Админка",
        auth_title="Вход в админку",
    )


@admin_bp.route("/admin/")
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
        return redirect(url_for("admin.admin_view"))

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
    return redirect(url_for("admin.admin_view"))


@admin_bp.route("/admin/update-row/<int:id_prod>", methods=["POST"])
@user_is_admin
def admin_update_row(id_prod):
    # Save inline table controls without opening the full product edit form.
    product = Product.query.get_or_404(id_prod)

    try:
        price_value = request.form.get("price", str(product.price)).replace(",", ".")
        new_price = Decimal(price_value)
    except (AttributeError, InvalidOperation):
        flash("Цена должна быть числом", "danger")
        return redirect(url_for("admin.admin_view"))

    if new_price <= 0:
        flash("Цена должна быть больше нуля", "danger")
        return redirect(url_for("admin.admin_view"))

    product.price = new_price
    product.is_active = request.form.get("is_active") == "true"

    try:
        new_order = int(request.form.get("order", product.order))
    except (TypeError, ValueError):
        new_order = product.order

    if new_order < 1:
        new_order = 1

    if product.order != new_order:
        change_order_number(product.id, new_order)
    else:
        db.session.commit()

    flash(f'Товар "{product.title}" сохранён!', "success")
    current_app.logger.info(
        f'Товар "{product.title}" сохранён в таблице админом ({current_user.id}) {current_user.name}'
    )
    return redirect(url_for("admin.admin_view"))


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
    return redirect(url_for("admin.admin_view"))
