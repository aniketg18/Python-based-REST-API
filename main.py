from bson import ObjectId
from fastapi import (
    FastAPI,
    HTTPException,
    status,
    Query,
    Depends,
    Request,
)
from pymongo.errors import DuplicateKeyError

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from schemas import (
    MovieCreate,
    MovieUpdate,
    MoviePatch,
    UserSignup,
    UserLogin,
    UserResponse,
    TokenResponse,
    RefreshRequest,
    UserRole,
)

from database import (
    check_database_connection,
    movies_collection,
    users_collection,
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    rotate_refresh_token,
    get_current_user,
)

app = FastAPI(
    title="Movie CRUD API",
    description="FastAPI connected to the existing MongoDB Atlas movies collection.",
    version="1.0.0",
)

limiter = Limiter(key_func=get_remote_address)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)


@app.get("/")
def home():
    return {"message": "Movie CRUD API is running"}


@app.get("/v1/health/database")
def database_health():
    try:
        result = check_database_connection()

        return {
            "status": "connected",
            **result,
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "DATABASE_UNAVAILABLE",
                "message": "Could not connect to the database.",
            },
        )

# creating a movie [POST]
@app.post("/v1/movies", status_code=status.HTTP_201_CREATED)
def create_movie(movie: MovieCreate):
    # Convert the validated Pydantic model into a dictionary.
    movie_data = movie.model_dump(exclude_none=True)

    # Insert the document into MongoDB.
    result = movies_collection.insert_one(movie_data)

    # Read the inserted document back from MongoDB.
    created_movie = movies_collection.find_one(
        {"_id": result.inserted_id}
    )

    if created_movie is None:
        raise HTTPException(
            status_code=500,
            detail="Movie was inserted but could not be retrieved.",
        )

    # MongoDB ObjectId is not directly JSON serializable.
    created_movie["_id"] = str(created_movie["_id"])

    return created_movie


# geting list of movies[GET]
# GET: List movies with pagination, filtering, and sorting.
@app.get("/v1/movies")
def get_movies(
    limit: int = Query(default=50, ge=1, le=10000),
    skip: int = Query(default=0, ge=0),
    year: int | None = Query(default=None, ge=1870, le=2100),
    genre: str | None = Query(default=None, min_length=1),
    title: str | None = Query(default=None, min_length=1, max_length=200),
    sort_by: str = Query(default="title", pattern="^(title|year)$"),
    order: str = Query(default="asc", pattern="^(asc|desc)$"),
):
    # Build the MongoDB filter from supplied parameters.
    import re

    movie_filter = {}

    if year is not None:
        movie_filter["year"] = year

    if genre is not None:
        movie_filter["genres"] = genre

    if title is not None:
        # Case-insensitive substring match on title.
        movie_filter["title"] = {
            "$regex": re.escape(title),
            "$options": "i",
        }

    # Select ascending or descending order.
    sort_direction = 1 if order == "asc" else -1

    # Filter, sort, then paginate inside MongoDB.
    movies = list(
        movies_collection.find(movie_filter)
        .sort(sort_by, sort_direction)
        .skip(skip)
        .limit(limit)
    )

    # Count all matching documents, not just this page.
    total_count = movies_collection.count_documents(movie_filter)

    # Convert MongoDB ObjectId values into JSON-compatible strings.
    for movie in movies:
        movie["_id"] = str(movie["_id"])

    return {
        "count": total_count,
        "limit": limit,
        "skip": skip,
        "sort_by": sort_by,
        "order": order,
        "filters": {
            "year": year,
            "genre": genre,
        },
        "movies": movies,
    }


# getting a movie from its ID[GET]
@app.get("/v1/movies/{movie_id}")
def get_movie(movie_id: str):
    # Check whether the supplied ID has valid MongoDB ObjectId format.
    if not ObjectId.is_valid(movie_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid movie ID format.",
        )

    # Convert the string ID into MongoDB's ObjectId type.
    movie = movies_collection.find_one(
        {"_id": ObjectId(movie_id)}
    )

    if movie is None:
        raise HTTPException(
            status_code=404,
            detail="Movie not found.",
        )

    movie["_id"] = str(movie["_id"])
    return movie


# updating a filed in the movie[PUT]

@app.put("/v1/movies/{movie_id}")
def update_movie(movie_id: str, movie: MovieUpdate):
    if not ObjectId.is_valid(movie_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid movie ID format.",
        )

    replacement = movie.model_dump()

    result = movies_collection.replace_one(
        {"_id": ObjectId(movie_id)},
        replacement,
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Movie not found.",
        )

    updated_movie = movies_collection.find_one(
        {"_id": ObjectId(movie_id)}
    )

    if updated_movie is None:
        raise HTTPException(
            status_code=404,
            detail="Movie not found after update.",
        )

    updated_movie["_id"] = str(updated_movie["_id"])
    return updated_movie


# partially updating a filed[PATCH]
@app.patch("/v1/movies/{movie_id}")
def patch_movie(movie_id: str, updates: MoviePatch):
    if not ObjectId.is_valid(movie_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid movie ID format.",
        )

    # Include only fields explicitly supplied by the client.
    update_data = updates.model_dump(exclude_unset=True)

    result = movies_collection.update_one(
        {"_id": ObjectId(movie_id)},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Movie not found.",
        )

    updated_movie = movies_collection.find_one(
        {"_id": ObjectId(movie_id)}
    )

    if updated_movie is None:
        raise HTTPException(
            status_code=404,
            detail="Movie not found after update.",
        )

    updated_movie["_id"] = str(updated_movie["_id"])
    return updated_movie

# deleting the records[DELETE]
@app.delete(
    "/v1/movies/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_movie(movie_id: str):
    if not ObjectId.is_valid(movie_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid movie ID format.",
        )

    result = movies_collection.delete_one(
        {"_id": ObjectId(movie_id)}
    )

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Movie not found.",
        )

    return None

#  authentication and login 
@app.post(
    "/v1/auth/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def signup(request: Request, user_data: UserSignup):
    email = user_data.email

    if users_collection.find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_document = {
        "email": email,
        "password_hash": hash_password(user_data.password),
        "role": UserRole.USER.value,
    }

    try:
        result = users_collection.insert_one(user_document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None

    return {
        "id": str(result.inserted_id),
        "email": email,
        "role": UserRole.USER,
    }



@app.post("/v1/auth/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login(request: Request, credentials: UserLogin):
    user = users_collection.find_one({"email": credentials.email})

    if user is None or not verify_password(
        credentials.password,
        user["password_hash"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = str(user["_id"])
    access_token = create_access_token(user_id)
    refresh_token = create_refresh_token(user_id)

    users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"refresh_token_hash": hash_refresh_token(refresh_token)}},
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 30 * 60,
    }



@app.get("/v1/auth/me", response_model=UserResponse)
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "role": current_user["role"],
    }


@app.post("/v1/auth/refresh", response_model=TokenResponse)
@limiter.limit("10/minute")
def refresh_tokens(request: Request, body: RefreshRequest):
    return rotate_refresh_token(body.refresh_token)
