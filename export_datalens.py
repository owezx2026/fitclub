"""Выгрузка плоских представлений для дашборда Yandex DataLens (CSV).

DataLens подключается к PostgreSQL напрямую; те же запросы оформлены как VIEW
в файле datalens_views.sql. CSV нужен для быстрой загрузки файлом.
"""
import csv
import sys

from sqlalchemy import text

from app import create_app
from app.extensions import db

QUERIES = {
    "bookings_flat.csv": """
        select b.id, b.status, b.created_at::date as booked_on, g.title, g.hall,
               g.starts_at, extract(hour from g.starts_at)::int as hour, t.full_name as trainer
        from bookings b join group_classes g on g.id=b.class_id join users t on t.id=g.trainer_id""",
    "visits_flat.csv": """
        select v.id, v.entered_at, v.entered_at::date as day, v.result, c.card_uid
        from visits v join access_cards c on c.id=v.card_id""",
    "memberships_flat.csv": """
        select m.id, p.name as plan, m.status, m.start_date, m.end_date, m.freeze_days_used, p.price
        from memberships m join plans p on p.id=m.plan_id""",
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    with create_app().app_context():
        for name, q in QUERIES.items():
            r = db.session.execute(text(q))
            with open(f"{out}/{name}", "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(r.keys())
                n = 0
                for row in r:
                    w.writerow(row)
                    n += 1
            print(name, n)
