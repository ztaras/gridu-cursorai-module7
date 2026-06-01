# Customer Support Ticket System

Flask REST API implementing core ticket management (FR-001 through FR-015) per the PRD.

## Features

- **Authentication** — JWT auth with bcrypt password hashing (cost factor 12), 24-hour token expiry
- **Ticket Creation (FR-001–004)** — Subject, description, priority, category, email, attachments with full validation
- **Ticket Assignment (FR-005–010)** — Manual and auto-assignment with history tracking
- **Status Management (FR-011–014)** — Enforced transition rules with audit log and notifications
- **Comments (FR-015)** — Public and internal comments with RBAC
- **Security** — Rate limiting, input sanitization, file upload validation, RBAC

## Setup

```bash
cd ex3-customer-support-prd
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

API runs at `http://localhost:5002`. Swagger UI at `http://localhost:5002/swagger-ui`.

## Screenshots

### Swagger UI

Interactive API documentation at `/swagger-ui`:

![Swagger UI](docs/screenshots/swagger-ui.png)

## Testing

```bash
source .venv/bin/activate
pytest
```

The test suite uses in-memory SQLite. Coverage threshold is enforced at 85%.

### Test Run Report

![Test run report](docs/screenshots/test-run.png)

### Coverage Report

![Coverage report](docs/screenshots/coverage-report.png)

To regenerate screenshots locally:

```bash
python3 ../scripts/capture_readme_screenshots.py
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register user |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Current user |
| GET | `/api/tickets` | List tickets |
| POST | `/api/tickets` | Create ticket |
| GET | `/api/tickets/:id` | Get ticket |
| PUT | `/api/tickets/:id` | Update ticket |
| DELETE | `/api/tickets/:id` | Delete ticket (admin) |
| PUT | `/api/tickets/:id/status` | Update status |
| POST | `/api/tickets/:id/assign` | Assign ticket |
| POST | `/api/tickets/:id/comments` | Add comment |
| GET | `/api/tickets/:id/comments` | List comments |
| GET | `/api/tickets/:id/history` | Ticket history |
