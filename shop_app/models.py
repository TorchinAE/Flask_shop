from datetime import datetime, timezone
from email.policy import default

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128), nullable=False, unique=True)
    text = db.Column(db.Text, nullable=False)
    picture = db.Column(db.String(256))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    timestamp = db.Column(
        db.DateTime, index=True, default=lambda: datetime.now(timezone.utc)
    )
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    added_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    cart_items = db.relationship(
        "Cart", backref="product", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Product {self.title}>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "text": self.text,
            "price": float(self.price),
            "picture": self.picture,
            "is_active": self.is_active,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(25), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    email = db.Column(db.String(128), nullable=False, unique=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    cart_items = db.relationship("Cart", backref="user", lazy="dynamic")

    def __repr__(self):
        return f"<User {self.name}>"

    def set_password(self, password):
        """Хеширование пароля"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Проверка пароля"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "is_admin": self.is_admin,
        }


class Cart(db.Model):
    __tablename__ = "cart"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    count = db.Column(db.Integer, default=1, nullable=False)
    sale_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", name="unique_user_product"),
    )

    def __repr__(self):
        return f"<Cart Item {self.id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "count": self.count,
            "total_price": (
                float(self.product.price * self.count) if self.product else 0
            ),
        }


class Favorite(db.Model):
    __tablename__ = "favorite"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)

    user = db.relationship("User", backref=db.backref("favorites", lazy="dynamic"))
    product = db.relationship(
        "Product", backref=db.backref("favorites", lazy="dynamic")
    )

    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", name="favor_unique_user_product"),
    )

    def __repr__(self):
        return f"<Favorite user_id={self.user_id} product_id={self.product_id}>"
