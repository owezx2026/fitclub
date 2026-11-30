# Проект FitClub

Система управления фитнес-клубом на **Flask + PostgreSQL**. Позволяет клиентам регистрироваться, покупать абонементы и записываться на групповые занятия, сотрудникам — вести занятия и проверять проход по картам доступа, администраторам — управлять пользователями, картами и смотреть аудит-лог.

## Возможности

| Раздел | Клиент | Сотрудник | Админ |
|--------|--------|-----------|-------|
| Регистрация / вход | ✅ | ✅ | ✅ |
| Личный кабинет, абонемент, записи | ✅ | — | — |
| Покупка и заморозка абонемента | ✅ | — | — |
| Расписание и запись на занятия | ✅ | ✅ (свои) | ✅ |
| Проверка прохода по карте | — | ✅ | ✅ |
| Управление пользователями и ролями | — | — | ✅ |
| Выдача и поиск карт доступа | — | — | ✅ |
| Журнал аудита | — | — | ✅ |

## Стек технологий

- **Python 3.12**, Flask 3.1
- **PostgreSQL 16** через SQLAlchemy
- Аутентификация: Flask-Login, bcrypt, серверные сессии
- Защита: CSRF (Flask-WTF), зашифрованные поля personal data (cryptography/Fernet), заголовки безопасности (CSP, X-Frame-Options, X-Content-Type-Options)
- Сборка и запуск: Docker, Docker Compose, Gunicorn
- Тесты: pytest

## Быстрый старт (Docker)

```bash
# 1. Клонируйте репозиторий
git clone https://github.com/owezx2026/fitclub.git
cd fitclub

# 2. Создайте файл переменных окружения
cp .env.example .env
# отредактируйте .env: укажите SECRET_KEY и сгенерируйте FIELD_ENCRYPTION_KEY

# 3. Поднимите базу и веб-приложение
docker compose up -d --build

# 4. Заполните базу тестовыми данными (один раз)
docker compose --profile seed run --rm seed

# 5. Откройте приложение
open http://localhost:8000
```

> ⚠️ `seed.py` сначала удаляет **все** таблицы. Запускайте сеялку только один раз после первого старта, а не при каждом пересоздании контейнеров.
>
> По HTTP куки с флагом `Secure` не работают, поэтому по умолчанию `COOKIE_SECURE=0`. За HTTPS-прокси поставьте `1`.

## Переменные окружения

См. [docs/ENV_VARS.md](docs/ENV_VARS.md).

## Структура проекта

```
fitclub/
├── app/
│   ├── __init__.py      # создание приложения, блюпринты, фильтры, хедери безопасности
│   ├── config.py        # конфигурация (переменные окружения)
│   ├── extensions.py    # db, login_manager, csrf
│   ├── security.py      # bcrypt, Fernet-шифрование, роли, аудит-лог
│   ├── models.py        # модели БД (User, Plan, Membership, AccessCard и др.)
│   ├── public.py        # главная, расписание, абонементы
│   ├── auth.py          # регистрация, вход, выход
│   ├── client.py        # личный кабинет клиента
│   ├── staff.py         # занятия, проход по карте
│   ├── admin.py         # пользователи, карты, аудит
│   ├── templates/       # HTML-шаблоны (Jinja2)
│   └── static/          # CSS
├── tests/               # pytest-тесты (безопасность, доступ, сессии)
├── seed.py              # наполнение БД тестовыми данными
├── export_datalens.py   # экспорт CSV для Yandex DataLens
├── run.py               # точка входа (gunicorn)
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## Эндпоинты

Полный список маршрутов, прав доступа и параметров — в [docs/ENDPOINTS.md](docs/ENDPOINTS.md).

## CLI-команды

### Заполнение базы тестовыми данными (`seed.py`)

```bash
# через Docker Compose
docker compose --profile seed run --rm seed

# локально
python seed.py
```

Создаёт таблицы, 3 плана абонементов, администратора, 8 тренеров, 600 клиентов, карты доступа, занятия, бронирования и визиты (всего ≥ 5000 записей).

### Экспорт для DataLens (`export_datalens.py`)

```bash
python export_datalens.py ./out
```

Генерирует CSV-файлы `bookings_flat.csv`, `visits_flat.csv`, `memberships_flat.csv` для загрузки в Yandex DataLens.

## Тестирование

```bash
# установить зависимости
pip install -r requirements.txt

# запустить тесты
pytest
```

Тесты находятся в `tests/` и проверяют хеширование паролей, шифрование ПИН-данных, CSRF-защиту, контроль доступа по ролям, защиту от IDOR, сессии, cookies, XSS, SQL-инъекции, заголовки безопасности, заморозку абонементов и уникальность карт.

Подробнее — [docs/TESTING.md](docs/TESTING.md).

## Безопасность

- Пароли хешируются bcrypt (rounds=12)
- Телефон и паспорт шифруются на уровне БД (Fernet, symmetric encryption)
- CSRF-защита на всех формах
- Сессии серверные с возможностью отзыва (`UserSession`)
- Блокировка аккаунта после 5 неудачных попыток входа на 15 минут
- Защитные заголовки: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy`
- Доступ к административным маршрутам только у роли `admin`

Подробнее — [docs/SECURITY.md](docs/SECURITY.md).

## Архитектура

Подробное описание моделей, связей и организации кода — в [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Развёртывание

```bash
docker compose up -d --build
```

Для production задайте в `.env` надёжные `SECRET_KEY` и `FIELD_ENCRYPTION_KEY`, включите `COOKIE_SECURE=1` и поставьте HTTPS-прокси перед контейнером.

Подробнее — [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Участие в разработке

1. Форкните репозиторий
2. Создайте ветку `git checkout -b feature/your-feature`
3. Внесите изменения и добавьте тесты
4. Убедитесь, что `pytest` проходит
5. Создайте Pull Request

Подробнее — [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).


