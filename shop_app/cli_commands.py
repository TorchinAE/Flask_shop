import click
import csv
import json
import os
from datetime import datetime, timezone
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from . import db

from flask.cli import with_appcontext


@click.command("insert_order")
@with_appcontext
def insert_order() -> None:
    """Проставляет порядок отображения товаров в базе данных"""
    from .models import Product, db

    products = Product.query.order_by(Product.order).all()
    order = 1
    for prod in products:
        prod.order = order
        order += 1
    db.session.commit()
    click.echo(f"✅ Проставлен порядок отображения товаров в базе данных {order} штук")


@click.command("create_csv")
@click.option(
    "--output", "-o", default="export_products.csv", help="Имя выходного файла"
)
@click.option(
    "--model",
    "-m",
    default="Product",
    type=click.Choice(["Product", "User", "Cart", "Favorite"], case_sensitive=False),
    help="Модель для экспорта",
)
@with_appcontext
def create_csv(output, model):
    """Экспорт данных из БД в CSV-файл."""
    # Динамический импорт модели
    if model == "Product":
        from .models import Product as Model
    elif model == "User":
        from .models import User as Model
    elif model == "Cart":
        from .models import Cart as Model
    elif model == "Favorite":
        from .models import Favorite as Model
    else:
        click.echo(f"❌ Модель '{model}' не поддерживается")
        return

    stmt = select(Model)
    records = db.session.execute(stmt).scalars().all()

    if not records:
        click.echo(f"⚠️  Таблица {model} пуста. Нечего экспортировать.")
        return

    columns = [col.name for col in Model.__table__.columns]

    # Запись в CSV
    with open(output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for record in records:
            row = {}
            for col in columns:
                val = getattr(record, col)
                if hasattr(val, "isoformat"):  # datetime
                    row[col] = val.isoformat()
                elif isinstance(val, (dict, list)):
                    row[col] = json.dumps(val, ensure_ascii=False)
                else:
                    row[col] = str(val) if val is not None else ""
            writer.writerow(row)

    click.echo(f"✅ Экспортировано {len(records)} записей в {output}")


@click.command("import_products")
@click.option(
    "--csv", "csv_file", default="export_products.csv", help="Путь к CSV файлу"
)
@with_appcontext
def import_products(csv_file) -> None:
    """Импортирует товары из CSV файла в базу данных"""

    from .models import Product, db, User

    if not os.path.exists(csv_file):
        click.echo(click.style(f"❌ Файл {csv_file} не найден!", fg="red"))
        return

    admin_email = os.getenv("ADMIN_USER_MAIL")
    admin_user = User.query.filter_by(email=admin_email).first()

    if not admin_user:
        name = os.getenv("ADMIN_USER_NAME")
        password = os.getenv("ADMIN_USER_PASSWORD")
        admin_user = User(
            name=name,
            email=admin_email,
            password_hash=generate_password_hash(password),
            is_admin=True,
        )
        db.session.add(admin_user)
        db.session.flush()
        click.echo(
            f"👤 Создан администратор name={name} email={admin_email} password={password}"
        )

    else:
        click.echo("👤 Администратор уже существует")

    count = 0
    skipped = 0

    with open(csv_file, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            existing = Product.query.filter_by(title=row["title"]).first()
            if existing:
                click.echo(f'⚠️  Пропущено: {row["title"]} (уже существует)')
                skipped += 1
                continue

            product = Product(
                title=row["title"],
                text=row["text"],
                picture=row["picture"],
                price=float(row["price"]),
                is_active=bool(row["is_active"]),
                order=int(row["order"]),
                added_by=admin_user.id,
                timestamp=datetime.now(timezone.utc),
            )

            db.session.add(product)
            count += 1
            click.echo(f'✅ Добавлено: {row["title"]}')

        db.session.commit()

    click.echo(click.style(f"\n🎉 Импортировано: {count} товаров", fg="green"))
    if skipped > 0:
        click.echo(click.style(f"⚠️  Пропущено: {skipped} товаров", fg="yellow"))
