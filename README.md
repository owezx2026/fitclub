# Проект fitclub

## Настройки

```bash
cp .env.example .env     # впиши SECRET_KEY и FIELD_ENCRYPTION_KEY
docker compose up -d --build
docker compose --profile seed run --rm seed
```

> seed.py сначала удаляет все таблицы, поэтому запускать его один раз, а не при каждом старте. Без него таблиц в БД нет.

> По HTTP куки с флагом Secure не работают, поэтому по умолчанию COOKIE_SECURE=0. За HTTPS-прокси поставь 1.


