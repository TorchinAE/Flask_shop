from flask import current_app, flash, redirect, url_for, render_template, Blueprint
from flask_login import login_required, current_user, logout_user, login_user
from werkzeug.security import generate_password_hash

from shop_app import User
from shop_app.forms import RegisterForm, UserForLogin
from .. import db

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login/", methods=["GET", "POST"])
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


@auth_bp.route("/logout/")
@login_required
def logout_view():
    current_app.logger.info(f"Выход из системы ({current_user.id}){current_user.name}")
    logout_user()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("index_view"))


@auth_bp.route("/register/", methods=["GET", "POST"])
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
