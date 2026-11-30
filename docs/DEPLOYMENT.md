# Развёртывание

Приложение упаковано в Docker и рассчитано на запуск через Docker Compose.

## Запуск через Docker Compose

```bash
cp .env.example .env
# отредактируйте .env (SECRET_KEY, FIELD_ENCRYPTION_KEY)

docker compose up -d --build
docker compose --profile seed run --rm seed
```

После этого приложение доступно на `http://localhost:8000`.

## Сервисы

| Сервис | Описание | Порт |
|--------|----------|------|
| `db` | PostgreSQL 16 Alpine | 5432 (внутри сети) |
| `web` | Приложение Flask через Gunicorn | 8000 |
| `seed` | Разовый контейнер для наполнения БД | — |

## Production-рекомендации

1. Задайте надёжные `SECRET_KEY` и `FIELD_ENCRYPTION_KEY` в `.env`.
2. Включите `COOKIE_SECURE=1`.
3. Поставьте HTTPS-прокси (Nginx / Traefik / cloud load balancer) перед контейнером `web`.
4. Ограничьте доступ к порту 5432 (база не должна быть доступна извне).
5. Используйте именованный Volume `pgdata` для сохранения данных базы (уже настроено в `docker-compose.yml`).

## Dockerfile

- Базовый образ: `python:3.12-slim`.
- Зависимости устанавливаются из `requirements.txt`.
- Приложение запускается от непривилегированного пользователя `fitclub` (uid 1000).
- Точка входа: `gunicorn --bind 0.0.0.0:8000 --workers 3 run:app`.

## Переменные окружения для docker-compose

Берутся из `.env` (`env_file`). Смотрите [docs/ENV_VARS.md](docs/ENV_VARS.md).