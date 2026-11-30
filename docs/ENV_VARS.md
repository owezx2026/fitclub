# Переменные окружения

Все переменные считываются из `.env` (или окружения). Пример файла: `.env.example`.

## Обязательные переменные

| Переменная | Описание | Пример |
|------------|----------|--------|
| `SECRET_KEY` | Секретный ключ Flask (для сессий и CSRF) | `change-me-long-random` |
| `DATABASE_URL` | Строка подключения к PostgreSQL | `postgresql+psycopg2://fitclub:fitclub@localhost:5432/fitclub` |
| `FIELD_ENCRYPTION_KEY` | Ключ Fernet для шифрования phone/passport | сгенерировать через `Fernet.generate_key()` |

## Необязательные переменные

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `COOKIE_SECURE` | Флаг `Secure` для куки сессии (`0` или `1`) | `0` |
| `POSTGRES_DB` | Имя базы (в docker-compose) | `fitclub` |
| `POSTGRES_USER` | Пользователь БД (в docker-compose) | `fitclub` |
| `POSTGRES_PASSWORD` | Пароль БД (в docker-compose) | `fitclub` |

## Пример `.env`

```env
SECRET_KEY=change-me-long-random
DATABASE_URL=postgresql+psycopg2://fitclub:fitclub@localhost:5432/fitclub
FIELD_ENCRYPTION_KEY=<сгенерированный-ключ-fernet>
COOKIE_SECURE=0
```

## Генерация ключей

```bash
# SECRET_KEY (любая длинная случайная строка)
openssl rand -hex 32

# FIELD_ENCRYPTION_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> ⚠️ `.env` не попадает в репозиторий (добавлен в `.gitignore`). Никогда не коммитьте реальные секреты.