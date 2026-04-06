<div align="center">

# Custom Auth + ACL Service

Backend-сервис с полностью собственной системой аутентификации и авторизации (RBAC), реализованный на Python + Django REST Framework.

[![Python](https://img.shields.io/badge/Python-3.14+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.17-red?style=for-the-badge)](https://www.django-rest-framework.org/)
[![License](https://img.shields.io/badge/License-MIT-black?style=for-the-badge)](#лицензия)

</div>

---

## Содержание

- [Обзор](#обзор)
- [Ключевые возможности](#ключевые-возможности)
- [Архитектура](#архитектура)
- [Модель доступа](#модель-доступа)
- [API](#api)
- [Быстрый старт](#быстрый-старт)
- [Конфигурация](#конфигурация)
- [Демо-данные](#демо-данные)
- [Сквозной пример](#сквозной-пример)
- [Структура проекта](#структура-проекта)
- [Тестирование](#тестирование)
- [Безопасность](#безопасность)
- [Roadmap](#roadmap)
- [Лицензия](#лицензия)

## Обзор

Проект реализует самостоятельную подсистему identity/access без опоры на готовые auth/token-механизмы фреймворка как основную логику.

Что уже реализовано:

- пользовательская модель `app_users` c soft-delete;
- собственный жизненный цикл сессий `user_sessions` с хранением только хеша токена;
- role-based access control с явной проверкой `role + resource + action`;
- API для администрирования правил и назначений ролей;
- mock-бизнес эндпоинты с корректными ответами `401` и `403`.

## Ключевые возможности

| Модуль | Возможности |
|---|---|
| Управление пользователем | регистрация, login, logout, обновление профиля, мягкое удаление аккаунта |
| Аутентификация | Bearer token, SHA-256 хеш токена, срок жизни, отзыв сессии |
| Авторизация | RBAC-таблицы (`roles`, `resources`, `actions`, `access_rules`, `user_roles`) |
| Админ API | управление правилами доступа и ролями пользователей |
| Демо слой | mock-эндпоинты с реальными ACL-проверками |
| QA | автотесты на 401/403, админские ACL-сценарии и soft-delete |

## Архитектура

```mermaid
flowchart LR
    A["Клиент"] --> B["/api/auth/login"]
    B --> C["Выдача UserSession токена"]
    A --> D["Запрос к защищенному API"]
    D --> E["BearerTokenAuthentication"]
    E --> F["Проверка user_sessions (hash + ttl + revoked + is_active)"]
    F --> G["HasResourceAccess"]
    G --> H["RBAC-проверка (user_roles + access_rules)"]
    H --> I["Доступ разрешен (200)"]
    H --> J["Доступ запрещен (403)"]
    E --> K["Не авторизован (401)"]
```

## Модель доступа

### Схема БД

**Identity**

- `app_users`: профиль, `password_hash`, `is_active`, timestamps, `deleted_at`
- `user_sessions`: хеш токена, выдача/истечение/отзыв токена

**RBAC**

- `roles`: справочник ролей (`admin`, `manager`, `viewer`)
- `resources`: защищаемые ресурсы (`mock_projects`, `mock_reports`, `acl_rules`)
- `actions`: действия (`read`, `write`, `manage`)
- `access_rules`: строки матрицы доступа (`role_id`, `resource_id`, `action_id`, `is_allowed`)
- `user_roles`: привязка ролей к пользователям

### Правила принятия решения

1. Если пользователь не идентифицирован -> `401 Unauthorized`.
2. Если пользователь идентифицирован, но для него нет соответствующего правила -> `403 Forbidden`.
3. Если разрешающее правило найдено (или роль `admin`) -> доступ предоставляется.

### Базовая матрица прав (seed)

| Роль | mock_projects:read | mock_reports:read | mock_reports:write | acl_rules:manage |
|---|---|---|---|---|
| admin | yes | yes | yes | yes |
| manager | yes | yes | yes | no |
| viewer | yes | no | no | no |

## API

### Аутентификация и профиль

| Метод | Endpoint | Описание |
|---|---|---|
| POST | `/api/auth/register/` | Регистрация пользователя |
| POST | `/api/auth/login/` | Вход по email/password |
| POST | `/api/auth/logout/` | Logout и отзыв текущей сессии |
| GET | `/api/auth/profile/` | Получение профиля |
| PATCH | `/api/auth/profile/` | Обновление профиля и/или пароля |
| DELETE | `/api/auth/profile/` | Soft-delete аккаунта (`is_active=false`) |

### Администрирование ACL (только для admin)

| Метод | Endpoint | Описание |
|---|---|---|
| GET | `/api/access/meta/` | Справочник ролей/ресурсов/действий |
| GET, POST | `/api/access/rules/` | Просмотр/создание правил |
| GET, PATCH, DELETE | `/api/access/rules/{id}/` | Получение/изменение/удаление правила |
| GET, POST | `/api/access/user-roles/` | Просмотр/назначение ролей |
| DELETE | `/api/access/user-roles/{id}/` | Удаление назначения роли |

### Mock-ресурсы

| Метод | Endpoint | Требуемое разрешение |
|---|---|---|
| GET | `/api/mock/projects/` | `mock_projects:read` |
| GET | `/api/mock/reports/` | `mock_reports:read` |
| POST | `/api/mock/reports/` | `mock_reports:write` |

## Быстрый старт

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Сервис будет доступен по адресу:

- `http://127.0.0.1:8000/api/...`

## Конфигурация

### Режим БД

По умолчанию используется SQLite.

Для переключения на PostgreSQL:

| Переменная | Пример |
|---|---|
| `DB_ENGINE` | `postgres` |
| `DB_NAME` | `auth_system` |
| `DB_USER` | `postgres` |
| `DB_PASSWORD` | `postgres` |
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `5432` |

### Параметры Django

| Переменная | Значение по умолчанию |
|---|---|
| `DJANGO_SECRET_KEY` | `dev-secret-key-for-local-tests` |
| `DJANGO_DEBUG` | `1` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` |

## Демо-данные

Команда:

```bash
python manage.py seed_demo_data
```

Создаваемые пользователи:

| Email | Пароль | Роль |
|---|---|---|
| `admin@example.com` | `Admin123!` | `admin` |
| `manager@example.com` | `Manager123!` | `manager` |
| `viewer@example.com` | `Viewer123!` | `viewer` |

## Сквозной пример

### 1) Login

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"viewer@example.com\",\"password\":\"Viewer123!\"}"
```

Берем `token` из ответа и делаем запрос к защищенному ресурсу:

```bash
curl http://127.0.0.1:8000/api/mock/projects/ \
  -H "Authorization: Bearer <TOKEN>"
```

### 2) Сценарий 403

```bash
curl -X POST http://127.0.0.1:8000/api/mock/reports/ \
  -H "Authorization: Bearer <VIEWER_TOKEN>" \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Черновик отчета\"}"
```

Ожидаемый результат для `viewer`: `403 Forbidden`.

## Структура проекта

```text
auth_system/
├── auth_system/
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── core/
│   ├── authentication.py
│   ├── models.py
│   ├── permissions.py
│   ├── security.py
│   ├── serializers.py
│   ├── services.py
│   ├── views.py
│   ├── tests.py
│   └── management/commands/seed_demo_data.py
├── requirements.txt
└── README.md
```

## Тестирование

Запуск:

```bash
python manage.py test
```

Покрытые сценарии:

- неавторизованный запрос возвращает `401`;
- авторизованный, но без прав, возвращает `403`;
- администратор может управлять ACL-правилами;
- soft-deleted пользователь больше не может выполнить login.

## Безопасность

- Пароли хранятся в PBKDF2 формате (`pbkdf2_sha256`).
- Токены не сохраняются в открытом виде, в БД хранится только SHA-256 хеш.
- Logout отзывает активную сессию.
- Soft-delete деактивирует аккаунт и инвалидирует активные сессии.

## Roadmap

- refresh token ротация и метаданные устройства сессии;
- аудит-лог изменений ACL;
- rate limiting для auth-endpoints;
- OpenAPI/Swagger документация;
- CI-пайплайн (lint + tests).

## Лицензия

MIT
