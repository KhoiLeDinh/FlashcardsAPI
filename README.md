# FlashcardsAPI

A Flashcards backend API built with **FastAPI**, **SQLAlchemy**, **PostgreSQL**, and **Redis**, paired with a lightweight static frontend served directly under `/ui` for interactive testing and request/response inspection during development.

---

## Key Features

* **Authentication & Security:** User registration and login, password hashing with **Argon2**, **JWT** token creation and verification, and encryption utilities for sensitive values.
* **Flashcard CRUD & Filtering:** Create, list, update, and delete flashcards, with filtering by `subject` and `keyword`.
* **Redis Caching & Cache Invalidation:** Caches flashcard list queries in Redis and invalidates cached entries when cards are created, updated, or deleted.
* **Idempotency & Rate Limiting:** Supports `Idempotency-Key` headers on creation requests to prevent duplicate records on retries, alongside request rate limiting.
* **Built-in Static UI (`/ui`):** Includes a sign-in/registration page (`index.html`), a flashcard create/edit/filter/delete workspace (`app.html`), and an **API Debug Output** panel showing HTTP method, status code, latency, and JSON payload.
* **Integration Tests:** Test suite powered by `pytest` and `TestClient` (`tests/conftest.py`, `tests/test_auth.py`, `tests/test_flashcards.py`).

---

```mermaid
flowchart TB
    subgraph ClientSide["Client / Browser"]
        UI["Static Frontend (/ui)<br/>index.html, app.html, api.js, style.css"]
        Client["API Consumers / curl / Swagger (/docs)"]
    end

    subgraph Edge["Reverse Proxy (Self-host / Cloud VM)"]
        Nginx["Nginx Reverse Proxy<br/>Port 80 / 443 (TLS & Proxy Headers)"]
    end

    subgraph DockerNet["Docker Network (Internal)"]
        subgraph App["FastAPI Application (Uvicorn :8000)"]
            Router["API Routers (/api/v1)<br/>auth, flashcards, health"]
            Deps["Dependencies & Middleware<br/>JWT Auth, Rate Limit, Idempotency"]
            Service["Service Layer<br/>auth_service, flashcard_service"]
            Security["Security Core<br/>Argon2 Hashing, JWT, Fernet Encryption"]
            ORM["SQLAlchemy ORM & Pydantic Schemas"]
            StaticMount["StaticFiles Mount (/ui)"]
        end

        subgraph DataStores["Persistence & Cache"]
            Redis[("Redis 7<br/>• Read Cache (Flashcards list)<br/>• Idempotency Keys<br/>• Rate Limit")]
            Postgres[("PostgreSQL 16<br/>• users table<br/>• flashcards table")]
        end
    end

    UI -->|HTTP / JSON + Bearer JWT + Idempotency-Key| Nginx
    Client -->|HTTP / JSON| Nginx
    Nginx -->|proxy_pass http://api:8000| Router
    Nginx -->|GET /ui/*| StaticMount

    Router --> Deps
    Deps -->|Check Rate Limit & Idempotency| Redis
    Deps --> Service
    Service --> Security
    Service -->|Cache Hit / Invalidate| Redis
    Service --> ORM
    ORM -->|SQL Queries| Postgres
