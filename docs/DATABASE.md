# Схема базы данных

Все модели описаны в `app/models.py` и реализованы через SQLAlchemy ORM.

## Диаграмма сущностей

```
┌─────────┐      ┌─────────────┐      ┌────────────┐
│  users  │      │   plans     │      │ group_classes│
├─────────┤      ├─────────────┤      ├────────────┤
│ id PK   │      │ id PK       │      │ id PK      │
│ email UQ│      │ name        │      │ title      │
│ password│      │ days        │      │ trainer_id │→ users.id
│ full_name│     │ price       │      │ hall       │
│ phone E │      │ max_freeze  │      │ starts_at  │
│ passport│      │ days        │      │ duration_min│
│ role    │      │             │      │ capacity   │
│ is_active│     │             │      └────────────┘
│ created_at│   └──────┬────────┘
└────┬─────┘           │
     │ 1              N
     │                 │
     │              ┌──┴───┐
     │              │bookings│
     │              ├────────┤
     └──┬──────────►│ id PK  │
        │          │ user_id│→ users.id
        N          │ class_id│→ group_classes.id
        │          │ status  │ booked/cancelled/attended
        │          └────┬────┘
        │               │
   ┌──┴───┐      ┌──────┴──────┐
   │memberships│     ┌──┴──┐     │
   ├─────────┤     │visits │     │
   │ id PK   │     ├───────┤     │
   │ user_id │→    │ id PK │     │
   │ plan_id │→    │ card_id│→ access_cards.id
   │ start_date│   │ entered_at│
   │ end_date  │   │ result  │ ok/denied_*
   │ status    │   └─────────┘
   │ plan      │
   └─────┬─────┘
         │
   ┌─────┴─────┐
   │access_cards│
   ├───────────┤
   │ id PK     │
   │ card_uid U│
   │ user_id   │→ users.id
   │ status    │ active/blocked
   │ issued_at │
   └───────────┘

┌─────────────┐
│  audit_log  │
├─────────────┤
│ id PK       │
│ user_id     │→ users.id
│ action      │
│ ip          │
│ details     │
│ created_at  │
└─────────────┘

┌─────────────────┐
│ user_sessions   │
├─────────────────┤
│ id PK           │
│ user_id         │→ users.id
│ token UQ        │
│ ip              │
│ created_at      │
│ revoked         │
└─────────────────┘
```

*E = зашифровано на уровне ORM (Fernet)*

## Таблицы и поля

### users
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | Идентификатор пользователя |
| `email` | String(120), UQ | Электронная почта (логин) |
| `password_hash` | String(100) | Хеш пароля bcrypt |
| `full_name` | String(120) | ФИО |
| `phone` | EncryptedString | Телефон (шифруется) |
| `passport` | EncryptedString | Паспортные данные (шифруются) |
| `role` | String(10) | `client` / `staff` / `admin` |
| `is_active_flag` | Boolean | Активен ли аккаунт |
| `failed_logins` | Integer | Счётчик неудачных попыток входа |
| `locked_until` | DateTime | Время до которого аккаунт заблокирован |
| `created_at` | DateTime | Дата регистрации |

Ограничение: `role in ('client','staff','admin')`.

### plans
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | Идентификатор тарифа |
| `name` | String(60) | Название (Месяц, Квартал, Год) |
| `days` | Integer | Срок действия в днях |
| `price` | Numeric(10,2) | Цена |
| `max_freeze_days` | Integer | Лимит дней заморозки |

### memberships
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `user_id` | Integer FK | Ссылка на `users` |
| `plan_id` | Integer FK | Ссылка на `plans` |
| `start_date` | Date | Дата начала |
| `end_date` | Date | Дата окончания |
| `status` | String(10) | `active` / `frozen` / `expired` |
| `frozen_from` | Date | Дата начала заморозки |
| `freeze_days_used` | Integer | Использовано дней заморозки |

Ограничение: `status in ('active','frozen','expired')`.

### access_cards
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `card_uid` | String(16), UQ | Уникальный идентификатор карты (HEX) |
| `user_id` | Integer FK | Ссылка на `users` |
| `status` | String(10) | `active` / `blocked` |
| `issued_at` | DateTime | Дата выдачи |

Ограничения: `card_uid ~ '^[0-9A-F]{8,16}$'`, `status in ('active','blocked')`.

### group_classes
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `title` | String(80) | Название занятия |
| `trainer_id` | Integer FK | Тренер (ссылка на `users`) |
| `hall` | String(30) | Зал |
| `starts_at` | DateTime | Время начала |
| `duration_min` | Integer | Продолжительность (минуты) |
| `capacity` | Integer | Вместимость |

Ограничение: `capacity > 0`.

### bookings
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `user_id` | Integer FK | Клиент |
| `class_id` | Integer FK | Занятие |
| `status` | String(10) | `booked` / `cancelled` / `attended` |
| `created_at` | DateTime | Дата записи |

Ограничение: уникальная пара `(user_id, class_id)`.

### visits
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `card_id` | Integer FK | Ссылка на `access_cards` |
| `entered_at` | DateTime | Время прохода |
| `result` | String(20) | `ok` / `denied_unknown` / `denied_blocked` / `denied_no_membership` |

### audit_log
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `user_id` | Integer FK | Кто совершил действие (может быть NULL) |
| `action` | String(40) | Код действия |
| `ip` | String(45) | IP-адрес |
| `details` | String(500) | Подробности |
| `created_at` | DateTime | Время действия |

### user_sessions
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer PK | |
| `user_id` | Integer FK | Пользователь |
| `token` | String(64), UQ | Токен сессии |
| `ip` | String(45) | IP-адрес |
| `created_at` | DateTime | Время создания |
| `revoked` | Boolean | Отозвана ли сессия |

## Шифрование

Поля `phone` и `passport` в таблице `users` используют тип `EncryptedString` (`app/security.py`). Значение шифруется алгоритмом **Fernet** (symmetричное шифрование) перед записью в PostgreSQL и расшифровывается при чтении через ORM. Ключ хранится в переменной окружения `FIELD_ENCRYPTION_KEY`.