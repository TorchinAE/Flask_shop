from flask import (
    redirect,
    url_for,
    jsonify,
    request,
    render_template,
    flash,
    current_app,
    Blueprint,
)
from flask_login import current_user, login_required

from shop_app import Product, Favorite
from shop_app.forms import UserProfileForm
from .. import app, db

user_bp = Blueprint("user", __name__)


@user_bp.route("/profile/", methods=["GET", "POST"])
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
            return redirect(url_for("user.profile_view"))
        else:
            flash("Ошибка валидации данных", "danger")

    return render_template("profile.html", user=current_user, form=form)


@user_bp.route("/favorite/")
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


@user_bp.route("/favorite/toggle/<int:product_id>", methods=["POST"])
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
        return redirect(url_for("auth.login_view"))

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
