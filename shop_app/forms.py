from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, SubmitField, TextAreaField, DecimalField, BooleanField
from wtforms.fields.numeric import IntegerField
from wtforms.fields.simple import PasswordField
from wtforms.validators import DataRequired, Length, NumberRange, Email


class ProductForm(FlaskForm):
    title = StringField(
        "Введите название товара",
        validators=[DataRequired(message="Обязательное поле"), Length(1, 128)],
    )
    text = TextAreaField(
        "Описание товара", validators=[DataRequired(message="Обязательное поле")]
    )
    picture = FileField(
        "Фото товара",
        validators=[
            FileAllowed(["jpg", "jpeg", "png", "gif", "webp"], "Только изображения!")
        ],
    )
    price = DecimalField(
        "Цена",
        validators=[
            DataRequired(),
            NumberRange(min=0.01, message="Цена должна быть положительной"),
        ],
    )
    is_active = BooleanField("Активность товара", default=True)
    order = IntegerField("Порядок отображения", validators=[NumberRange(min=1)])
    submit = SubmitField("Добавить")


class UserForLogin(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Обязательное поле"),
            Length(3, 64),
            Email(message="Некорректный email"),
        ],
    )
    password = PasswordField(
        "Ваш пароль",
        validators=[DataRequired(message="Обязательное поле"), Length(1, 128)],
    )
    submit = SubmitField("Войти")


class UserProfileForm(FlaskForm):
    name = StringField(
        "Имя", validators=[DataRequired(message="Обязательное поле"), Length(3, 25)]
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Обязательное поле"),
            Length(3, 64),
            Email(message="Некорректный email"),
        ],
    )
    submit = SubmitField("Изменить")


class RegisterForm(FlaskForm):
    name = StringField(
        "Имя", validators=[DataRequired(message="Обязательное поле"), Length(3, 25)]
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Обязательное поле"),
            Length(3, 64),
            Email(message="Некорректный email"),
        ],
    )
    password = PasswordField(
        "Ваш пароль",
        validators=[DataRequired(message="Обязательное поле"), Length(1, 128)],
    )
    password2 = PasswordField(
        "Повторите пароль",
        validators=[DataRequired(message="Обязательное поле"), Length(1, 128)],
    )
    submit = SubmitField("Зарегистрировать")
