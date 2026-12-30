"""Main FastAPI application entrypoint for CodeGuardian AI."""
import sys
from pathlib import Path

# Ensure backend directory is in Python module search path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.core.database import check_db_health, close_mongo_connection, connect_to_mongo
from app.core.rate_limiter import limiter
from app.routers import auth_router, user_router, review_router, analytics_router, github_router

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("codeguardian.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager for startup and shutdown hooks."""
    logger.info("Initializing CodeGuardian AI API...")
    try:
        await connect_to_mongo()
    except Exception as exc:
        logger.error(f"Could not connect to configured MongoDB URI: {exc}")
    yield
    logger.info("Shutting down CodeGuardian AI API...")
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Enterprise-grade AI-powered code review and optimization API.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/v1/openapi.json"
)

# Attach rate limiter to app state
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "detail": "You have reached the temporary request rate limit. Please wait a moment and try again."
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Check if this is a PyMongo or connection error
    exc_type = type(exc).__name__
    if "PyMongoError" in exc_type or "ServerSelectionTimeoutError" in exc_type or "AutoReconnect" in exc_type:
        logger.error(f"MongoDB connection error during {request.method} {request.url.path}: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Database service is temporarily unreachable. Please verify your MongoDB connection and try again shortly."
            }
        )
    if isinstance(exc, RuntimeError) and "Database is not connected" in str(exc):
        detail = (
            "MongoDB Atlas rejected the connection (TLS/IP Access List check). "
            "Add your current IP address in MongoDB Atlas Network Access and try again."
            if "Network Access" in str(exc) or "TLS" in str(exc)
            else "The database service is currently unavailable. Please verify your MongoDB connection and try again."
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": detail}
        )
    logger.error(f"Unhandled exception during {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "We encountered an unexpected server issue while processing your request. Please try again shortly."}
    )

# Configure CORS
_cors_origins = list(dict.fromkeys([
    *settings.ALLOWED_ORIGINS,
    "https://code-guardian-ai-kappa.vercel.app",
]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=r"^https://code-guardian-ai(?:-[a-z0-9-]+)?\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
async def root():
    """Root info endpoint."""
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "status": "online",
        "documentation": "/docs"
    }


@app.get("/api/v1/health", tags=["System"])
async def health_check():
    """Health check endpoint probing database connectivity."""
    db_health = await check_db_health()
    is_healthy = db_health.get("status") == "connected"
    return JSONResponse(
        status_code=status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "app": settings.APP_NAME,
            "status": "healthy" if is_healthy else "degraded",
            "environment": settings.APP_ENV,
            "database": db_health
        }
    )


# Mount API routers
app.include_router(auth_router.router, prefix="/api/v1")
app.include_router(user_router.router, prefix="/api/v1")
app.include_router(review_router.router, prefix="/api/v1")
app.include_router(analytics_router.router, prefix="/api/v1")
app.include_router(github_router.router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
