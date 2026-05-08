from datetime import datetime, timezone
import os
import uuid

from flask_login import login_user, current_user, login_required, logout_user
from flask import (
    flash,
    redirect,
    render_template,
    url_for,
    request,
    current_app,
    jsonify,
)
from flask_mail import Message
from werkzeug.datastructures import FileStorage
from werkzeug.security import generate_password_hash

from . import app, db, login_manager, mail
from .decorators import user_is_admin
from .forms import ProductForm, UserForLogin, RegisterForm, UserProfileForm
from .helpers import change_order_number
from .models import Product, User, Cart, Favorite


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def generate_unique_filename(filename):
    """Генерирует уникальное имя файла"""
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else "jpg"
    return f"{uuid.uuid4().hex}.{ext}"


@app.route("/", methods=["GET"])
def index_view():
    page = request.args.get("page", 1, type=int)
    per_page = app.config.get("PAGINATION", 10)
    offset = (page - 1) * per_page
    quantity = Product.query.count()

    is_admin = current_user.is_authenticated and current_user.is_admin
    favorite = []
    if current_user.is_authenticated:
        favor = Favorite.query.filter_by(user_id=current_user.id).all()
        favorite = [fav.product_id for fav in favor]

    if is_admin:
        products = (
            Product.query.order_by(Product.order.asc())
            .offset(offset)
            .limit(per_page)
            .all()
        )
    else:
        products = (
            Product.query.filter_by(is_active=True)
            .order_by(Product.order.asc())
            .offset(offset)
            .limit(per_page)
            .all()
        )
    total_pages = (quantity + per_page - 1) // per_page
    return render_template(
        "products.html",
        products=products,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        offset=offset,
        favorite=favorite,
        name_items="Все товары",
    )


@app.route("/login/", methods=["GET", "POST"])
def login_view():
    if current_user.is_authenticated:
        return redirect(url_for("index_view"))

    form = UserForLogin()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if not user or not user.check_password(form.password.data):
            flash("Не верный адрес или пароль", "danger")
            current_app.logger.warning(f"Попытка входа. Не верный пароль. {form.email}")
            return render_template("login.html", form=form)
        login_user(user)
        flash(f"Добро пожаловать, {user.name}!", "success")
        current_app.logger.info(
            f"Вход в систему ({current_user.id}){current_user.name}"
        )
        return redirect(url_for("index_view"))
    return render_template("login.html", form=form)


@app.route("/profile/", methods=["GET", "POST"])
@login_required
def profile_view():
    form = UserProfileForm(obj=current_user)
    if request.method == "POST":
        if form.validate_on_submit():
            current_user.name = form.name.data
            current_user.email = form.email.data

            db.session.commit()
            flash("Профиль обновлён успешно!", "success")
            current_app.logger.info(
                f"Обновление профиля ({current_user.id}) {current_user.name}"
            )
            return redirect(url_for("profile_view"))
        else:
            flash("Ошибка валидации данных", "danger")

    return render_template("profile.html", user=current_user, form=form)


@app.route("/admin/")
@login_required
@user_is_admin
def admin_view():
    products = Product.query.order_by(Product.order.asc()).all()
    return render_template("admin.html", products=products, name_items="Все товары Админ панель")


@app.route("/admin/edit/<int:id_prod>", methods=["GET", "POST"])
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


@app.route("/admin/toggle-active/<int:id_prod>", methods=["POST"])
@user_is_admin
def admin_toggle_active(id_prod):
    product = Product.query.get_or_404(id_prod)
    product.is_active = not product.is_active
    db.session.commit()
    current_app.logger.info(
        f'Статус товара "{product.title}" изменён на {product.is_active} админом ({current_user.id}) {current_user.name}'
    )
    return redirect(url_for("admin_view"))


@app.route("/admin/delete/<int:id_prod>", methods=["POST"])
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


@app.route("/logout/")
@login_required
def logout_view():
    current_app.logger.info(f"Выход из системы ({current_user.id}){current_user.name}")
    logout_user()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("index_view"))


@app.route("/register/", methods=["GET", "POST"])
def register_view():
    form = RegisterForm()
    if form.validate_on_submit():
        if form.password.data != form.password2.data:
            flash("Повторите пароль", "danger")
            return render_template("register.html", form=form)

        # Проверка, существует ли пользователь
        existing_user = User.query.filter_by(name=form.name.data).first()
        if existing_user:
            flash("Имя пользователя уже занято", "danger")
            return render_template("register.html", form=form)
        existing_user_email = User.query.filter_by(email=form.email.data).first()
        if existing_user_email:
            flash("Пользователь с данной почтой уже существует", "danger")
            return render_template("register.html", form=form)

        user = User(
            name=form.name.data,
            email=form.email.data if hasattr(form, "email") else None,
            password_hash=generate_password_hash(form.password.data),
        )
        db.session.add(user)
        db.session.commit()

        flash(f"Регистрация успешна! Добро пожаловать {user.name}.", "success")
        current_app.logger.info(
            f"Регистрация нового пользователя ({user.id}) {user.name}"
        )
        login_user(user)
        return redirect(url_for("index_view"))
    return render_template("register.html", form=form)


@app.route("/products/<int:product_id>")
def product_detail_view(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


@app.route("/favorite/")
@login_required
def product_favorite_view():
    page = request.args.get("page", 1, type=int)
    per_page = app.config.get("PAGINATION", 10)
    offset = (page - 1) * per_page
    products_id = (
        Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.id).all()
    )
    product_ids = [product.product_id for product in products_id]
    products = Product.query.filter(Product.id.in_(product_ids)).all()
    quantity = len(products)
    total_pages = (quantity + per_page - 1) // per_page
    return render_template(
        "products.html",
        products=products,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        offset=offset,
        favorite=product_ids,
        name_items="Избранные товары",
    )


@app.route("/product/add", methods=["GET", "POST"])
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

    return render_template("product_add.html", form=form, name_items='Новый товар')


@app.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    quantity = int(request.form.get("quantity", 1))
    product = Product.query.get_or_404(product_id)

    cart_item = Cart.query.filter_by(
        user_id=current_user.id, product_id=product_id, sale_at=None
    ).first()

    if cart_item:
        cart_item.count += quantity
        flash(f'Количество товара "{product.title}" увеличено на {quantity}', "success")
    else:
        cart_item = Cart(user_id=current_user.id, product_id=product_id, count=quantity)
        db.session.add(cart_item)
        flash(f'Товар "{product.title}" добавлен в корзину', "success")

    db.session.commit()
    return redirect(url_for("cart_view"))


@app.route("/cart/", methods=["GET"])
@login_required
def cart_view():
    cart_items = Cart.query.filter_by(user_id=current_user.id, sale_at=None).all()
    total_price = sum(
        item.product.price * item.count for item in cart_items if item.product
    )
    favorites = Favorite.query.filter_by(user_id=current_user.id)
    favorite = [fav.product_id for fav in favorites]
    return render_template(
        "cart.html",
        cart_items=cart_items,
        total_price=total_price,
        favorite=favorite,
        name_items="Корзина"
    )


@app.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    cart_item = Cart.query.get_or_404(item_id)

    if cart_item.user_id != current_user.id:
        flash("У вас нет прав для удаления этого товара", "danger")
        return redirect(url_for("cart_view"))

    db.session.delete(cart_item)
    db.session.commit()

    flash("Товар удалён из корзины", "success")
    return redirect(url_for("cart_view"))


@app.route("/cart/update/<int:item_id>", methods=["POST"])
@login_required
def update_cart_item(item_id):
    cart_item = Cart.query.get_or_404(item_id)

    if cart_item.user_id != current_user.id:
        return jsonify({"success": False, "error": "unauthorized"}), 403

    new_count = int(request.form.get("count", 1))

    if new_count < 1:
        db.session.delete(cart_item)
        message = "Товар удалён из корзины"
    else:
        cart_item.count = new_count
        message = "Количество обновлено"
    db.session.commit()

    return jsonify(
        {
            "success": True,
            "message": message,
            "new_count": new_count,
            "item_total": (
                cart_item.product.price * new_count if cart_item.product else 0
            ),
        }
    )


@app.route("/checkout/", methods=["POST"])
@login_required
def checkout_view():

    today = datetime.now()
    formatted_date = today.strftime("%Y-%m-%d %H:%M:%S")
    cart_items = Cart.query.filter_by(user_id=current_user.id, sale_at=None).all()
    if not cart_items:
        flash("Ваша корзина пуста", "warning")
        return redirect(url_for("index_view"))

    subject = f"{current_user.name} Ваш заказ от {formatted_date}"
    recipients = [current_user.email]
    msg = Message(subject=subject, recipients=recipients)
    text = f"Добрый день, {current_user.name}! \nВаш заказ от {formatted_date} оформлен.\n\n"
    text += "В ближайшее время с Вами свяжется наш Менеджер.\n\n Ваш заказ:\n"
    total_price = 0
    for item in cart_items:
        text += f"- {item.product.title} - {item.count}шт. = {item.product.price} * {item.count} = "
        text += f"{item.product.price * item.count} руб.\n"
        total_price += item.product.price * item.count
    text += f"Итого: {total_price:.2f} руб.\n\n"
    text += f"С уважением, {os.getenv('NAME_COMPANY')}."
    msg.body = text
    try:
        mail.send(msg)
        checkout_text = ""
        for item in cart_items:
            item.sale_at = datetime.now(timezone.utc)
            checkout_text += f"- {item.product.title} - {item.count}\n"
        db.session.commit()

        current_app.logger.info(
            f"\nЗаказ размещен {current_user.name}({current_user.id})\n{checkout_text}Итого: {total_price}руб.\n"
        )
        flash("Заказ размещён!", category="message")
    except Exception as e:
        db.session.rollback()
        current_app.logger.warning(f"Ошибка отправки заказа: {e}")
        flash("Ошибка отправки заказа", "danger")
    return redirect(url_for("index_view"))


@app.route("/favorite/toggle/<int:product_id>", methods=["POST"])
def change_favorite_view(product_id):
    if not current_user.is_authenticated:
        if (
            request.is_json
            or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        ):
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "unauthorized",
                        "message": "Пожалуйста, войдите в систему",
                    }
                ),
                401,
            )
        return redirect(url_for("login_view"))

    product = Product.query.get_or_404(product_id)
    favorite = Favorite.query.filter_by(
        user_id=current_user.id, product_id=product_id
    ).first()

    if favorite:
        db.session.delete(favorite)
        db.session.commit()
        return jsonify(
            {"success": True, "action": "removed", "message": "Удалено из избранного"}
        )
    else:
        favorite_product = Favorite(user_id=current_user.id, product_id=product_id)
        db.session.add(favorite_product)
        db.session.commit()
        return jsonify(
            {"success": True, "action": "added", "message": "Добавлено в избранное"}
        )


@app.route("/contacts/", methods=["GET"])
def contacts_view():
    return render_template("contacts.html", contact=app.config.get("CONTACTS"))
