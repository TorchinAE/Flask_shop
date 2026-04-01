import click
import csv
import os
from datetime import datetime, timezone

from flask import current_app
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
    click.echo(f'✅ Проставлен порядок отображения товаров в базе данных {order} штук')


@click.command("import_products")
@click.option("--csv", "csv_file", default="products_def.csv", help="Путь к CSV файлу")
@with_appcontext
def import_products(csv_file) -> None:
    """Импортирует товары из CSV файла в базу данных"""

    from .models import Product, db

    if not os.path.exists(csv_file):
        click.echo(click.style(f"❌ Файл {csv_file} не найден!", fg="red"))
        return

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
                is_active=bool(int(row["is_active"])),
                added_by=int(row["added_by"]),
                timestamp=datetime.now(timezone.utc),
            )

            db.session.add(product)
            count += 1
            click.echo(f'✅ Добавлено: {row["title"]}')

        db.session.commit()

    click.echo(click.style(f"\n🎉 Импортировано: {count} товаров", fg="green"))
    if skipped > 0:
        click.echo(click.style(f"⚠️  Пропущено: {skipped} товаров", fg="yellow"))
