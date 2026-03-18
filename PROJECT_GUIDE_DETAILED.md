# AmaniLink Gateway: Detailed Learning Guide

## 1) What this project is doing

This project is a FastAPI backend focused on user authentication.

At the moment, the implemented user-auth features are:
- User registration
- User login
- Access token + refresh token issuance
- Refresh token rotation (based on config)
- Logout with token revocation (blacklist)
- Current user profile lookup (`/me`)


## 2) Current health check and audit result

A full in-process smoke test was run successfully for these endpoints:
- `GET /health` -> `200`
- `POST /api/v1/auth/register` -> `201`
- `POST /api/v1/auth/login` -> `200`
- `GET /api/v1/auth/me` -> `200`
- `POST /api/v1/auth/refresh` -> `200`
- `POST /api/v1/auth/logout` -> `200`

The test confirms that your current auth flow is working end-to-end in your current environment.


## 3) How one auth request moves through the system

Example: `POST /api/v1/auth/register`

1. Request enters FastAPI app in `app/main.py`.
2. Middleware in `app/main.py` assigns/propagates `X-Trace-Id`.
3. Router in `app/routes/auth.py` receives `/auth/register`.
4. Route creates `AuthService` from `app/services/auth_service.py`.
5. Service calls `UserRepository` from `app/repositories/user_repo.py`.
6. Repository uses SQLAlchemy session from `app/db/session.py`.
7. ORM model `User` from `app/models/user.py` maps object <-> `users` table.
8. Password is hashed via `app/utils/security.py`.
9. JWT access/refresh tokens are generated in `app/utils/security.py`.
10. Response schema serialization uses `app/schemas/user.py`.


## 4) Folder-by-folder explanation

### `app/`
Main application package.

Why it exists:
- Keeps all backend app code in one importable package (`app.*`).
- Makes startup command straightforward: `uvicorn app.main:app --reload`.

Contains:
- `main.py` (application factory, middleware, startup/shutdown)
- `config.py` (settings from `.env`)
- `dependencies.py` (shared FastAPI dependencies, especially auth guard)
- `db/` (database engine/session/base)
- `models/` (SQLAlchemy ORM classes)
- `repositories/` (database query/write layer)
- `services/` (business logic layer)
- `routes/` (HTTP endpoint layer)
- `schemas/` (Pydantic request/response data contracts)
- `utils/` (reusable helper logic)


### `app/db/`
Database infrastructure.

Why it exists:
- Central place for DB connection and session lifecycle.
- Isolates SQLAlchemy setup from route/business logic files.

Files:
- `base.py`:
  - Defines `Base` (`DeclarativeBase`) used by all ORM models.
  - Significance: all models must inherit from the same base for metadata management.
- `session.py`:
  - Creates async SQLAlchemy engine from `DATABASE_URL`.
  - Defines session factory (`AsyncSessionLocal`).
  - Defines `get_db()` dependency for route injection.
  - Defines `init_db()` that runs `Base.metadata.create_all` at startup.
  - Significance: prevents missing-table errors for current models.
- `__init__.py`:
  - Marks folder as Python package.


### `app/models/`
ORM model definitions.

Why it exists:
- Represents DB tables as Python classes.
- Keeps schema structure and constraints close to code.

Files:
- `user.py`:
  - Defines `User` table and columns.
  - Includes UUID primary key, email/username uniqueness, account flags, timestamps.
  - Includes `TimestampMixin` for created/updated columns.
- `__init__.py`:
  - Exports model symbols to simplify imports.


### `app/repositories/`
Data access layer.

Why it exists:
- Encapsulates SQL queries and persistence operations.
- Keeps service/business layer cleaner.

Files:
- `user_repo.py`:
  - `create_user(...)`
  - `get_by_email(...)`
  - `get_by_id(...)`
  - Handles commit + refresh.
- `__init__.py`:
  - Package marker.


### `app/services/`
Business logic layer.

Why it exists:
- Routes should stay thin.
- Real auth behavior (register/login/logout/refresh) should live in reusable services.

Files:
- `auth_service.py`:
  - `AuthService` orchestrates repository + security helpers.
  - `TokenBlacklist` handles token revocation via Redis or in-memory fallback.
  - `_blacklist` singleton and `get_blacklist_manager()` accessor.
- `__init__.py`:
  - Package marker.


### `app/routes/`
HTTP endpoints layer.

Why it exists:
- Receives API requests and sends API responses.
- Delegates work to service layer.

Files:
- `auth.py`:
  - `/register`, `/login`, `/logout`, `/refresh`, `/me`.
  - Uses Pydantic schemas and dependency injection.
- `__init__.py`:
  - Package marker.


### `app/schemas/`
Pydantic data contracts.

Why it exists:
- Validates request data.
- Standardizes response data.

Files:
- `user.py`:
  - `UserCreate`, `UserOut`, `LoginIn`, `LogoutIn`, `TokenPair`.
  - `UserOut` has `from_attributes=True` to serialize ORM objects directly.
- `__init__.py`:
  - Package marker.


### `app/utils/`
Reusable helper logic.

Why it exists:
- Keep shared helpers out of business/routes files.

Files:
- `security.py`:
  - password hashing/verification
  - JWT creation and decoding
  - token TTL helper
- `logging.py`:
  - application logger setup
  - trace-id filter so log format always has `trace_id`
- `__init__.py`:
  - Package marker.


### `tests/`
Testing package placeholder.

Why it exists:
- Dedicated location for test modules.
- Currently only contains `__init__.py`; test files can be added next.


## 5) Root-level file explanation

### `README.md`
Project overview, setup instructions, auth endpoint test data, and DB reset instructions.

### `requirements.txt`
Pinned Python dependencies for reproducible installs.

### `Makefile`
Convenience command:
- `make run` -> runs `python3 -m uvicorn app.main:app --reload`

### `.env`
Local environment configuration values used by `app/config.py`.
Contains secrets and should not be committed.

### `.env.example`
Template for required environment variables.
Currently empty and should be filled so new developers know required keys.

### `.gitignore`
Git ignore rules.


## 6) Package-by-package explanation (what and why)

### Web/API
- `fastapi`:
  - Main API framework.
  - Gives routing, dependency injection, validation integration, docs.
- `uvicorn[standard]`:
  - ASGI server used to run FastAPI app.
  - `[standard]` includes useful production/dev extras.

### Database
- `sqlalchemy`:
  - ORM + database toolkit.
  - Used for engine, sessions, models, and queries.
- `asyncpg`:
  - Async PostgreSQL driver.
  - SQLAlchemy async engine uses this driver.
- `alembic`:
  - Database migration tool for SQLAlchemy (future schema evolution).

### Configuration and validation
- `pydantic`:
  - Data validation and schema modeling.
  - Used in request/response schemas.
- `pydantic-settings`:
  - Loads typed settings from env files/environment variables.
- `python-dotenv`:
  - Reads `.env` file values in development.

### Security/auth
- `python-jose[cryptography]`:
  - JWT encode/decode and crypto backend.
- `passlib[argon2]`:
  - Password hashing framework with Argon2 support.
- `argon2-cffi`:
  - Required Argon2 backend implementation.
  - Without this, password hashing throws `MissingBackendError`.

### Cache/traffic
- `redis`:
  - Used here for token blacklist storage (revocation).
  - In-memory fallback exists if Redis unavailable.

### Testing/tooling
- `pytest`:
  - Test framework.
- `pytest-asyncio`:
  - Async test support for pytest.
- `httpx`:
  - HTTP client for tests and FastAPI TestClient internals.


## 7) File-by-file role map (auth-focused)

- `app/main.py`:
  - Creates FastAPI app
  - registers middleware and routes
  - startup/shutdown lifecycle
  - initializes DB tables (`init_db`) and blacklist manager
- `app/config.py`:
  - Typed config values (`settings` singleton)
- `app/dependencies.py`:
  - `get_current_user` auth guard dependency
- `app/routes/auth.py`:
  - HTTP endpoints for auth
- `app/services/auth_service.py`:
  - Core auth business logic + blacklist manager
- `app/repositories/user_repo.py`:
  - DB operations for users
- `app/models/user.py`:
  - `users` table model
- `app/schemas/user.py`:
  - Data contracts for auth endpoints
- `app/db/base.py`:
  - SQLAlchemy declarative base
- `app/db/session.py`:
  - DB engine/session factory/dependency/init
- `app/utils/security.py`:
  - Password and JWT helpers
- `app/utils/logging.py`:
  - Structured logging with trace IDs


## 8) Important design patterns used

- Layered architecture:
  - routes -> services -> repositories -> database
- Dependency injection (FastAPI `Depends`):
  - DB session and current-user auth checks
- App factory pattern:
  - `create_app()` returns configured FastAPI instance
- Token revocation pattern:
  - JWT `jti` values are blacklisted
- Startup lifecycle initialization:
  - DB schema initialization and Redis init on app startup


## 9) Commands you will use often

### Run app

```bash
make run
```

### Direct run

```bash
uvicorn app.main:app --reload
```

### Install dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip list
```

### Reset data for auth testing

```bash
PGPASSWORD=root psql -h localhost -U nemwel -d amanilink -c "TRUNCATE TABLE users CASCADE;"
```

### Full schema reset

```bash
PGPASSWORD=root psql -h localhost -U nemwel -d amanilink -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
```


## 10) Beginner notes and cautions

- `DATABASE_URL` in `.env` must match your real PostgreSQL username/password/database.
- Redis is optional in this implementation because in-memory blacklist fallback exists.
- If you change model fields, you should eventually manage schema changes with Alembic migrations.
- Keep `SECRET_KEY` private and different between dev/staging/prod.
- For production, avoid relying on `create_all` startup schema creation; use migration scripts.
- Current model has `is_staff` column default `True`, while repository registration uses `is_staff=False`; registration still creates non-staff users because repository passes explicit value.


## 11) Suggested next learning steps

1. Add pytest tests for each auth endpoint.
2. Add proper Alembic migration for the `users` table.
3. Add role-based authorization checks (staff vs non-staff).
4. Add structured error handlers for consistent API error shapes.
5. Fill `.env.example` with required keys and sample placeholders.
