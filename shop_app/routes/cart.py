import os
from datetime import datetime, timezone
from flask import (
    redirect,
    url_for,
    flash,
    request,
    jsonify,
    render_template,
    Blueprint,
    current_app,
)
from flask_login import current_user, login_required
from .. import db, mail
from shop_app import Cart, Product, Favorite

from flask_mail import Message

cart_bp = Blueprint("cart", __name__)


@cart_bp.route("/cart/", methods=["GET"])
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
        name_items="Корзина",
    )


@cart_bp.route("/cart/add/<int:product_id>", methods=["POST"])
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
    return redirect(url_for("cart.cart_view"))


@cart_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    cart_item = Cart.query.get_or_404(item_id)

    if cart_item.user_id != current_user.id:
        flash("У вас нет прав для удаления этого товара", "danger")
        return redirect(url_for("cart.cart_view"))

    db.session.delete(cart_item)
    db.session.commit()

    flash("Товар удалён из корзины", "success")
    return redirect(url_for("cart.cart_view"))


@cart_bp.route("/cart/update/<int:item_id>", methods=["POST"])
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


@cart_bp.route("/checkout/", methods=["POST"])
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
        #flash("Заказ размещён!", category="message")
        return render_template('bay.html')
    except Exception as e:
        db.session.rollback()
        current_app.logger.warning(f"Ошибка отправки заказа: {e}")
        flash("Ошибка отправки заказа", "danger")
    return redirect(url_for("index_view"))
