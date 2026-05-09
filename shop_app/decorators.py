from functools import wraps
from flask import current_app, flash, redirect, url_for
from flask_login import current_user


def user_is_admin(f):
    """Доступ для администраторов."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Пожалуйста, войдите в систему", "warning")
            # Admin-only routes use the .env-backed admin login, not public auth.
            return redirect(url_for("admin.admin_login_view"))

        if not current_user.is_admin:
            flash("У вас нет прав администратора", "danger")
            current_app.logger.warning(
                f"Попытка входа в admin панель: user_id={current_user.id}, name={current_user.name}"
            )
            return redirect(url_for("admin.admin_login_view"))

        return f(*args, **kwargs)

    return decorated_function
