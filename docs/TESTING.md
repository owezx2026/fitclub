# Тестирование

Тесты находятся в каталоге `tests/` и запускаются через **pytest**.

## Запуск

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить все тесты
pytest

# Запустить с подробным выводом
pytest -v
```

> Тесты требуют доступную базу PostgreSQL. По умолчанию используется `fitclub_test` на `localhost:5432` (см. `tests/conftest.py`).

## Что покрыто тестами

| Тест | Проверка |
|------|----------|
| `test_password_is_hashed_bcrypt` | Пароль хешируется bcrypt и не хранится в открытом виде |
| `test_pii_encrypted_in_db_and_decrypted_in_orm` | Телефон/паспорт зашифрованы в БД, расшифровываются через ORM |
| `test_post_without_csrf_rejected` | POST без CSRF-токена отклоняется (400) |
| `test_guest_redirected_from_cabinet` | Неаутентифицированный пользователь редиректится на `/login` |
| `test_client_cannot_open_admin_by_url` | Клиент получает 403 на админские страницы |
| `test_staff_cannot_open_admin` | Сотрудник не попадает в админку, но открывает `/staff/classes` |
| `test_idor_cancel_foreign_booking` | Клиент не может отменить чужую бронь (защита IDOR) |
| `test_registration_cannot_set_admin_role` | Через форму регистрации роль всегда `client` |
| `test_session_cookie_flags` | Куки имеют `HttpOnly` и `SameSite=Lax` |
| `test_revoked_session_denied` | Отозванная сессия больше не даёт доступа |
| `test_account_lockout_after_failed_logins` | Блокировка после 5 неудачных попыток |
| `test_xss_escaped_in_output` | XSS- payload экранируется в HTML |
| `test_sql_injection_in_login` | SQL-инъекция в поле email не пробивает аутентификацию |
| `test_security_headers` | Заголовки `X-Frame-Options` и `Content-Security-Policy` присутствуют |
| `test_freeze_extends_membership` | Заморозка продлевает срок абонемента |
| `test_freeze_limit` | Заморозка ограничена лимитом плана |
| `test_card_uid_unique_in_db` | Уникальность `card_uid` на уровне БД |
| `test_card_uid_format_check` | Формат `card_uid` (HEX) проверяется на уровне БД |

## Фикстуры

- `app` — создаёт приложение с тестовой конфигурацией, чистит и создаёт таблицы, заполняет стартовые данные (план, пользователи admin/staff/c1/c2, занятие, абонемент).
- `client` — тестовый клиент Flask.
- Вспомогательные функции: `csrf(client, url)` (извлечение токена из формы), `login(client, email, password)`.