from flask_login import current_user
from flask import (
    render_template,
    request,
)

from . import app, login_manager
from .models import Product, User, Favorite


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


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


@app.route("/contacts/", methods=["GET"])
def contacts_view():
    return render_template("contacts.html", contact=app.config.get("CONTACTS"))
