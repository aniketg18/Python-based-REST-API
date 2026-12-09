# Movie CRUD API

## Project Overview
This project is a Python-based REST API built with FastAPI and MongoDB Atlas. It manages a collection of movies (the `sample_mflix` dataset) through full CRUD operations. It also has a secure authentication system using JWT access and refresh tokens. The project was built step by step to learn API design, input validation, authentication, rate limiting, testing, and query performance tuning.

## Key Features
- Create, read, update (PUT), partially update (PATCH), and delete movies
- Pagination, filtering (year, genre, title search), and sorting handled inside MongoDB
- Strict request validation with Pydantic (unknown fields rejected, length and range limits)
- User signup and login with Argon2 password hashing
- JWT access tokens (30 minutes) and refresh tokens (7 days)
- Refresh token rotation: each refresh token works once, and only its SHA-256 hash is stored
- Rate limiting on auth endpoints (signup 5/min, login 5/min, refresh 10/min)
- Role model (`user` / `admin`) with an admin-only dependency ready to use
- Database health check endpoint
- Consistent error responses (400 invalid ID, 404 not found, 409 duplicate email, 422 validation, 503 database unavailable)
- Auto-generated Python client built from the OpenAPI schema
- Benchmark and query-plan scripts for performance analysis
- Automated tests that run without a real database

## Project Structure
```
03_api_crud/
├── main.py                  # FastAPI app, all routes
├── auth.py                  # Password hashing, JWT creation/validation, token rotation
├── database.py              # MongoDB connection and collections
├── schemas.py               # Pydantic request/response models and enums
├── requirements.txt         # Dependencies
├── .env.example             # Template for required environment variables
├── client_demo.py           # Example usage of the generated client
├── benchmark_movies.py      # Times fetching 10,000 movies
├── inspect_movie_query.py   # Shows indexes and MongoDB query plan
├── check_mongodb.py         # Quick connection check
├── test_connection.py       # Quick Atlas connection script
├── notes                    # Performance measurements
└── generated_client/        # Python client generated from the OpenAPI schema

tests/
└── test_main.py             # API tests using an in-memory fake collection
```

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API status |
| GET | `/v1/health/database` | Database connectivity check |
| POST | `/v1/movies` | Create a movie |
| GET | `/v1/movies` | List movies (limit, skip, year, genre, title, sort_by, order) |
| GET | `/v1/movies/{movie_id}` | Get one movie |
| PUT | `/v1/movies/{movie_id}` | Replace a movie |
| PATCH | `/v1/movies/{movie_id}` | Update selected fields |
| DELETE | `/v1/movies/{movie_id}` | Delete a movie |
| POST | `/v1/auth/signup` | Register a user |
| POST | `/v1/auth/login` | Get access and refresh tokens |
| POST | `/v1/auth/refresh` | Exchange a refresh token for a new pair |
| GET | `/v1/auth/me` | Current user profile (requires access token) |

## Concepts Demonstrated
- REST API design and versioned routes
- CRUD operations with MongoDB
- Request validation and custom validators with Pydantic
- Enumerations for user roles
- Password hashing and JWT authentication
- Refresh token rotation and hashed token storage
- Dependency injection with FastAPI `Depends`
- Rate limiting
- Server-side pagination, filtering, and sorting
- Safe regex search using `re.escape`
- Environment-based configuration with `.env`
- Query profiling and performance optimization (10,000 documents: ~11,201 ms down to ~7,242 ms; the MongoDB query itself takes ~43 ms)
- OpenAPI client generation
- Unit testing with pytest, fakes, and monkeypatching

## Technologies Used
- Python
- FastAPI
- Uvicorn
- MongoDB Atlas
- PyMongo
- Pydantic
- PyJWT
- pwdlib (Argon2)
- SlowAPI
- python-dotenv
- pytest

## Getting Started
1. Create and activate a virtual environment, then install dependencies:
   ```
   pip install -r requirements.txt pytest
   ```
2. Copy `.env.example` to `.env` and fill in your own values:
   ```
   MONGODB_URI=your-mongodb-connection-string
   JWT_SECRET_KEY=a-long-random-secret
   MONGODB_DATABASE=sample_mflix
   MONGODB_COLLECTION=movies
   ```
3. Run the server:
   ```
   uvicorn main:app --reload
   ```
4. Open the interactive docs at `http://127.0.0.1:8000/docs`.
5. Run the tests:
   ```
   pytest tests/
   ```
