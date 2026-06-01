# Blog Platform REST API

A Flask REST API for a blogging platform with JWT authentication, CRUD operations, comments, categories, and search.

## Features

- **JWT Authentication** — register, login, token refresh, and protected routes
- **Blog Posts** — full CRUD with draft/published status and pagination
- **Comments** — nested replies on posts
- **Categories** — create, read, update, delete
- **Search** — full-text search across posts with category/author filters
- **Swagger UI** — interactive API docs at `/swagger-ui`
- **Validation** — Marshmallow schemas with structured error responses
- **Redis Caching** — version-based cache invalidation for posts, categories, and search
- **Database Indexes** — composite indexes on frequently queried columns
- **Test Suite** — pytest with fixtures and 85%+ coverage

## Tech Stack

- Flask + Flask-Smorest (OpenAPI / Swagger UI)
- SQLAlchemy + Flask-Migrate
- Marshmallow
- Flask-JWT-Extended
- Redis + Flask-Caching
- pytest + pytest-cov

## Setup

```bash
cd ex1-2-backend-blog-api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Start Redis locally for caching in development (`redis-server`), or set `REDIS_URL` in `.env`.

The API runs at `http://localhost:5001`. Swagger UI is at `http://localhost:5001/swagger-ui`.

## Screenshots

### Swagger UI

Interactive API documentation at `/swagger-ui`:

![Swagger UI](docs/screenshots/swagger-ui.png)

## Testing

```bash
pytest
```

The test suite uses in-memory SQLite and SimpleCache. Coverage threshold is enforced at 85%.

### Test Run Report

![Test run report](docs/screenshots/test-run.png)

### Coverage Report

![Coverage report](docs/screenshots/coverage-report.png)

To regenerate screenshots locally:

```bash
python3 ../scripts/capture_readme_screenshots.py
```

## Caching

Read-heavy endpoints cache serialized responses in Redis:

- `GET /api/posts` and `GET /api/posts/<id>`
- `GET /api/categories` and `GET /api/categories/<id>`
- `GET /api/search`

Cache keys use version counters that bump on writes, so stale data is never served after mutations.

## Database Indexes

Composite indexes optimize common query patterns:

- Posts: `(status, created_at)`, `(author_id, status)`, `(category_id, status)`
- Comments: `(post_id, parent_id)`, `(post_id, created_at)`
- Users: `(is_active)`

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register a new user |
| POST | `/api/auth/login` | Login and receive JWT tokens |
| POST | `/api/auth/refresh` | Refresh access token |
| GET | `/api/auth/me` | Get current user profile |

### Posts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/posts` | List posts (paginated) |
| POST | `/api/posts` | Create a post (auth required) |
| GET | `/api/posts/<id>` | Get a single post |
| PUT | `/api/posts/<id>` | Update a post (author only) |
| DELETE | `/api/posts/<id>` | Delete a post (author only) |

### Comments

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/posts/<post_id>/comments` | List top-level comments |
| POST | `/api/posts/<post_id>/comments` | Add a comment (auth required) |
| GET | `/api/comments/<id>` | Get a comment |
| PUT | `/api/comments/<id>` | Update a comment (author only) |
| DELETE | `/api/comments/<id>` | Delete a comment (author only) |

### Categories

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/categories` | List all categories |
| POST | `/api/categories` | Create a category (auth required) |
| GET | `/api/categories/<id>` | Get a category |
| PUT | `/api/categories/<id>` | Update a category (auth required) |
| DELETE | `/api/categories/<id>` | Delete a category (auth required) |

### Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/search?q=...` | Search posts by keyword |
| GET | `/api/search?category=...` | Filter by category slug/name |
| GET | `/api/search?author=...` | Filter by author username/email |

## Example Usage

```bash
# Register
curl -X POST http://localhost:5001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"jane","email":"jane@example.com","password":"secret123"}'

# Login
curl -X POST http://localhost:5001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"jane@example.com","password":"secret123"}'

# Create a post
curl -X POST http://localhost:5001/api/posts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"title":"Hello World","content":"My first post","status":"published"}'

# Search
curl "http://localhost:5001/api/search?q=hello"
```

## Error Responses

All errors return JSON with a `message` field. Validation errors include an `errors` object:

```json
{
  "message": "Validation failed",
  "errors": {
    "password": ["Length must be between 8 and 128."]
  }
}
```
