# AmaniLink Gateway

> *Amani (Swahili) - Peace, Safety.*

**AmaniLink Gateway** is a specialized **Pre-Authorization & Benefits Gateway** that acts as a secure, intelligent bridge between healthcare providers and insurance adjudication systems.

In the insurance world, hospitals (Providers) must verify whether a patient's policy covers a specific procedure - such as an MRI or specialized surgery - **before** the service is rendered. AmaniLink is the *Smart Entry Point* that validates these requests, enforces security and usage policies, and routes them to the appropriate internal services.

---

## The Problem It Solves

| Problem | Description | Solution |
|---|---|---|
| **Duplicate Submissions** | Hospital systems suffer from "retry loops" - slow networks cause staff to submit the same request multiple times, leading to the same benefit being authorized 5x and causing massive financial leakage. | **Idempotency Layer** |
| **System Overload** | Unregulated EMR (Electronic Medical Record) systems can overwhelm insurance backends with automated status checks. | **Rate Limiting** |
| **Tight Coupling** | Insurance adjudication logic changes frequently. The API layer should not care *how* a claim is processed - only that it received a valid request. | **Gateway & Service Patterns** |

---

## System Design & Patterns

### 1. Gateway Pattern
A **single entry point** that handles authentication, request logging, and routing. No request reaches an internal service without passing through this gate.

### 2. Service Pattern
FastAPI route handlers (path operations) are kept thin. All business logic lives in dedicated service classes - e.g., `PreAuthService` — which contain the insurance rule logic. Routes call services; services do the work.

### 3. Idempotency Layer
Every pre-authorization request must include an `Idempotency-Key` header. The system handles three states:

| State | Behaviour |
|---|---|
| **New Key** | Process the request normally and cache the result. |
| **Key In Progress** | A second request with the same key arrives while the first is still processing → return `409 Conflict`. |
| **Key Completed** | Request already processed → return the cached response immediately, no reprocessing. |

> Backed by **Redis** (production) or an in-memory dictionary (demo mode).

### 4. Rate Limiting
A **Sliding Window** middleware restricts how many requests a specific `Provider-ID` can make per minute. This protects the core insurance engine from being overwhelmed by any single provider's system.

> Demo implementation uses an in-memory dictionary. Production-ready implementation uses Redis.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Language | Python 3.12 |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Validation | Pydantic v2 |
| Auth | JWT (python-jose) |
| Password Hashing | bcrypt (passlib) |
| Idempotency Store | Redis / In-memory dict |
| Server | Uvicorn |

---

## Project Structure

```
amanilink_gateway/
├── app/
│   ├── main.py               # App entry point, middleware registration
│   ├── config.py             # Environment settings
│   ├── dependencies.py       # Shared dependencies (auth guards etc.)
│   ├── routes/               # Route handlers (thin controllers)
│   ├── services/             # Business logic layer
│   ├── repositories/         # Database access layer
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response schemas
│   └── db/                   # DB session and connection setup
└── tests/                    # Pytest test suite
```

---

## Local Setup

### Prerequisites
- Python 3.12+
- PostgreSQL running locally
- (Optional) Redis for idempotency store

### Standard Environment Setup Workflow

Use this every time you clone or restructure the project:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip list
```

### Steps

```bash
# 1. Clone the repository
git clone git@github.com:Nemwel-Boniface/amanilink_gateway.git
cd amanilink_gateway

# 2. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 3.1 Verify installed packages
pip list

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your DB credentials and secret key

# 5. Run the development server
make run or
uvicorn app.main:app --reload
```

### Alternative Run Command

If you prefer running Uvicorn directly:

```bash
uvicorn app.main:app --reload
```

The API will be live at `http://localhost:8000`
Interactive docs available at `http://localhost:8000/docs`

---

## Key API Concepts

- All pre-authorization requests **must** include an `Idempotency-Key` header.
- All provider requests **must** include a `Provider-ID` header, which is subject to rate limiting.
- Authentication is handled via **Bearer JWT tokens**.

---

## License

MIT License. See [LICENSE](./LICENSE) for details.

---

> This project has been built as a learning project to explore FastAPI, clean architecture, and real-world insurance system patterns.