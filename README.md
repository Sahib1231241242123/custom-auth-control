<div align="center">

# Custom Auth + ACL Service

Production-style backend with a fully custom authentication and authorization layer (RBAC), built on Python + Django REST Framework.

[![Python](https://img.shields.io/badge/Python-3.14+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.17-red?style=for-the-badge)](https://www.django-rest-framework.org/)
[![License](https://img.shields.io/badge/License-MIT-black?style=for-the-badge)](#license)

</div>

---

## Contents

- [Overview](#overview)
- [Core Features](#core-features)
- [Architecture](#architecture)
- [Access Control Model](#access-control-model)
- [API Surface](#api-surface)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Demo Data](#demo-data)
- [End-to-End Example](#end-to-end-example)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Security Notes](#security-notes)
- [Roadmap](#roadmap)
- [License](#license)

## Overview

This project implements a custom identity and access subsystem without relying on framework auth/token features as a core mechanism.

What is implemented:

- custom user model (`app_users`) with soft-delete semantics
- custom session token lifecycle (`user_sessions`) with hashed token storage
- role-based access control with explicit `role + resource + action` rules
- admin API for reading/updating authorization rules and role assignments
- protected mock business endpoints returning proper `401` / `403`

## Core Features

| Module | Capabilities |
|---|---|
| User management | registration, login, logout, profile update, soft-delete account |
| Authentication | Bearer token, token hashing (SHA-256), expiration, revocation |
| Authorization | RBAC tables (`roles`, `resources`, `actions`, `access_rules`, `user_roles`) |
| Admin ACL API | manage access rules and assign/remove roles |
| Demo business layer | mock endpoints with real permission checks |
| QA | automated tests for 401/403, ACL admin flow, soft-delete login block |

## Architecture

```mermaid
flowchart LR
    A["Client"] --> B["/api/auth/login"]
    B --> C["UserSession token issue"]
    A --> D["Protected API call"]
    D --> E["BearerTokenAuthentication"]
    E --> F["user_sessions lookup (hash + ttl + revoked + is_active)"]
    F --> G["HasResourceAccess permission"]
    G --> H["RBAC check (user_roles + access_rules)"]
    H --> I["Resource response (200)"]
    H --> J["Forbidden (403)"]
    E --> K["Unauthorized (401)"]
```

## Access Control Model

### Database schema

**Identity**

- `app_users`: profile data, `password_hash`, `is_active`, timestamps, `deleted_at`
- `user_sessions`: token hash, issue/expiry/revocation timestamps

**RBAC**

- `roles`: logical role catalog (`admin`, `manager`, `viewer`)
- `resources`: protected resource catalog (`mock_projects`, `mock_reports`, `acl_rules`)
- `actions`: operation catalog (`read`, `write`, `manage`)
- `access_rules`: permission matrix rows (`role_id`, `resource_id`, `action_id`, `is_allowed`)
- `user_roles`: user-to-role mapping

### Decision rules

1. If request has no valid authenticated user -> `401 Unauthorized`.
2. If authenticated user has no matching ACL rule for required resource/action -> `403 Forbidden`.
3. If matching allowed rule exists (or role is `admin`) -> access granted.

### Default permission matrix (seed)

| Role | mock_projects:read | mock_reports:read | mock_reports:write | acl_rules:manage |
|---|---|---|---|---|
| admin | yes | yes | yes | yes |
| manager | yes | yes | yes | no |
| viewer | yes | no | no | no |

## API Surface

### Authentication & profile

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Register user |
| POST | `/api/auth/login/` | Login by email/password |
| POST | `/api/auth/logout/` | Revoke current session token |
| GET | `/api/auth/profile/` | Get current profile |
| PATCH | `/api/auth/profile/` | Update profile and/or password |
| DELETE | `/api/auth/profile/` | Soft-delete account (`is_active=false`) |

### ACL administration (admin only)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/access/meta/` | Roles/resources/actions dictionary |
| GET, POST | `/api/access/rules/` | List/create access rules |
| GET, PATCH, DELETE | `/api/access/rules/{id}/` | Read/update/delete rule |
| GET, POST | `/api/access/user-roles/` | List/assign roles |
| DELETE | `/api/access/user-roles/{id}/` | Remove role assignment |

### Mock business resources

| Method | Endpoint | Required permission |
|---|---|---|
| GET | `/api/mock/projects/` | `mock_projects:read` |
| GET | `/api/mock/reports/` | `mock_reports:read` |
| POST | `/api/mock/reports/` | `mock_reports:write` |

## Quick Start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Service will be available at:

- `http://127.0.0.1:8000/api/...`

## Configuration

### Database mode

SQLite is used by default.

To switch to PostgreSQL set:

| Variable | Example |
|---|---|
| `DB_ENGINE` | `postgres` |
| `DB_NAME` | `auth_system` |
| `DB_USER` | `postgres` |
| `DB_PASSWORD` | `postgres` |
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `5432` |

### Django runtime

| Variable | Default |
|---|---|
| `DJANGO_SECRET_KEY` | `dev-secret-key-for-local-tests` |
| `DJANGO_DEBUG` | `1` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` |

## Demo Data

Seed command:

```bash
python manage.py seed_demo_data
```

Generated users:

| Email | Password | Role |
|---|---|---|
| `admin@example.com` | `Admin123!` | `admin` |
| `manager@example.com` | `Manager123!` | `manager` |
| `viewer@example.com` | `Viewer123!` | `viewer` |

## End-to-End Example

### 1) Login

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"viewer@example.com\",\"password\":\"Viewer123!\"}"
```

Take `token` from response and call protected endpoint:

```bash
curl http://127.0.0.1:8000/api/mock/projects/ \
  -H "Authorization: Bearer <TOKEN>"
```

### 2) Forbidden scenario

```bash
curl -X POST http://127.0.0.1:8000/api/mock/reports/ \
  -H "Authorization: Bearer <VIEWER_TOKEN>" \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Report draft\"}"
```

Expected result for `viewer`: `403 Forbidden`.

## Project Structure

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

## Testing

Run tests:

```bash
python manage.py test
```

Covered scenarios:

- unauthorized request returns `401`
- authenticated but not allowed request returns `403`
- admin can manage ACL rules
- soft-deleted account cannot login again

## Security Notes

- Passwords are stored with PBKDF2 hashing (`pbkdf2_sha256` format).
- Access tokens are never stored in plain text; only SHA-256 hash is persisted.
- Logout revokes active session token.
- Soft-delete deactivates account and invalidates all active sessions.

## Roadmap

- refresh token rotation and session device metadata
- audit log for ACL mutations
- rate limiting for auth endpoints
- OpenAPI/Swagger docs
- CI pipeline with lint + tests

## License

MIT
