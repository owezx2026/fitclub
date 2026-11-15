"""Заполнение БД тестовыми данными: >= 5000 записей в основных таблицах."""
import random
from datetime import date, datetime, timedelta

from app import create_app
from app.extensions import db
from app.models import (AccessCard, Booking, GroupClass, Membership, Plan, User, Visit)
from app.security import hash_password

random.seed(48)
N_CLIENTS, N_CLASSES, N_BOOKINGS, N_VISITS = 600, 300, 5200, 6000
SURNAMES = ["Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов", "Соколов", "Лебедев",
            "Козлов", "Новиков", "Морозов", "Волков", "Зайцев", "Павлов", "Фёдоров"]
NAMES = ["Александр", "Дмитрий", "Максим", "Иван", "Артём", "Анна", "Мария", "Елена", "Ольга", "Дарья"]
TITLES = [("Йога", "Зал 1"), ("Пилатес", "Зал 1"), ("Кроссфит", "Зал 2"), ("Зумба", "Зал 3"),
          ("Стретчинг", "Зал 1"), ("Степ-аэробика", "Зал 3"), ("Бокс", "Зал 2"), ("Табата", "Зал 2")]


def main():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        pw = hash_password("Test12345")          # один хеш на всех: bcrypt медленный
        plans = [Plan(name="Месяц", days=30, price=2500, max_freeze_days=7),
                 Plan(name="Квартал", days=90, price=6500, max_freeze_days=14),
                 Plan(name="Год", days=365, price=19000, max_freeze_days=30)]
        db.session.add_all(plans)
        admin = User(email="admin@fitclub.local", full_name="Администратор", role="admin",
                     password_hash=hash_password("Admin12345"), phone="+79000000000")
        trainers = [User(email=f"trainer{i}@fitclub.local", full_name=f"Тренер {SURNAMES[i]}",
                         role="staff", password_hash=pw, phone=f"+7900111000{i}") for i in range(8)]
        db.session.add_all([admin] + trainers)
        clients = []
        for i in range(N_CLIENTS):
            clients.append(User(email=f"client{i}@mail.test",
                                full_name=f"{random.choice(SURNAMES)} {random.choice(NAMES)}",
                                phone=f"+7900{random.randint(1000000, 9999999)}",
                                passport=f"{random.randint(1000, 9999)} {random.randint(100000, 999999)}",
                                password_hash=pw, role="client"))
        db.session.add_all(clients)
        db.session.flush()

        today = date.today()
        for c in clients:
            plan = random.choice(plans)
            start = today - timedelta(days=random.randint(0, plan.days + 30))
            end = start + timedelta(days=plan.days)
            status = "expired" if end < today else "active"
            used = random.randint(0, plan.max_freeze_days) if status == "active" else 0
            db.session.add(Membership(user_id=c.id, plan_id=plan.id, start_date=start,
                                      end_date=end, status=status, freeze_days_used=used))
        cards = [AccessCard(card_uid=f"{(0xA0000000 + c.id):08X}", user_id=c.id,
                            status="blocked" if random.random() < 0.03 else "active") for c in clients]
        db.session.add_all(cards)

        classes = []
        for i in range(N_CLASSES):
            t, hall = random.choice(TITLES)
            dt = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(
                days=random.randint(-60, 30), hours=random.randint(7, 21) - datetime.now().hour)
            classes.append(GroupClass(title=t, hall=hall, trainer_id=random.choice(trainers).id,
                                      starts_at=dt, duration_min=random.choice((45, 60, 90)),
                                      capacity=random.choice((10, 15, 20))))
        db.session.add_all(classes)
        db.session.flush()

        seen, rows = set(), []
        while len(rows) < N_BOOKINGS:
            c, k = random.choice(clients), random.choice(classes)
            if (c.id, k.id) in seen:
                continue
            seen.add((c.id, k.id))
            past = k.starts_at < datetime.now()
            st = random.choices(("attended", "cancelled"), (85, 15))[0] if past else \
                random.choices(("booked", "cancelled"), (90, 10))[0]
            rows.append(Booking(user_id=c.id, class_id=k.id, status=st,
                                created_at=k.starts_at - timedelta(days=random.randint(1, 10))))
        db.session.add_all(rows)

        res = ["ok"] * 90 + ["denied_no_membership"] * 7 + ["denied_blocked"] * 3
        db.session.add_all([Visit(card_id=random.choice(cards).id,
                                  entered_at=datetime.now() - timedelta(
                                      days=random.randint(0, 90), minutes=random.randint(0, 1439)),
                                  result=random.choice(res)) for _ in range(N_VISITS)])
        db.session.commit()
        print("users", User.query.count(), "bookings", Booking.query.count(),
              "visits", Visit.query.count(), "classes", GroupClass.query.count())


if __name__ == "__main__":
    main()
