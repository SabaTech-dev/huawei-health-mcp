"""
FastAPI main application for Huawei Health MCP Backend API.
"""

from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .storage import get_storage, close_storage, Storage
from .auth import OAuthManager, OAuthError, verify_api_token
from .huawei_client import HuaweiClient, HuaweiAPIError
from .models import (
    HealthCheckResponse,
    ErrorResponse,
    HeartRateData,
    HeartRateResponse,
    SleepData,
    SpO2Data,
    SpO2Response,
    StepsData,
    StressData,
    StressResponse,
    TemperatureData,
    TemperatureResponse,
    ECGData,
    ECGResponse,
    WorkoutData,
    WorkoutResponse,
    DailyHealthSummary,
    TokenResponse,
    OAuthCallbackRequest,
    RefreshTokenRequest,
)

settings = get_settings()

# Global instances
storage: Optional[Storage] = None
oauth_manager: Optional[OAuthManager] = None
huawei_client: Optional[HuaweiClient] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global storage, oauth_manager, huawei_client

    # Startup
    storage = await get_storage()
    oauth_manager = OAuthManager(storage)
    huawei_client = HuaweiClient(oauth_manager, storage)

    yield

    # Shutdown
    if huawei_client:
        await huawei_client.close()
    await close_storage()


# Create FastAPI app
# H-01 (auditoría web 18-dic): Swagger/OpenAPI desactivados — la superficie pública
# queda cubierta además por regla CF 403 en /docs,/redoc,/openapi.json (card 47d4152f).
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend API for Huawei Health MCP Server",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

def configure_cors(target: FastAPI, origins: list) -> None:
    """F-02: apply an explicit CORS allowlist. Wildcards are rejected."""
    # empty list = middleware present but no origin allowed (fail-closed)
    if "*" in origins:
        raise ValueError("CORS wildcard origin is not allowed (F-02)")
    target.add_middleware(
        CORSMiddleware,
        allow_origins=list(origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )


# F-02: explicit allowlist from settings (CORS_ORIGINS env, comma-separated)
configure_cors(app, get_settings().cors_origins)


# --- Dependencies ---


def get_oauth_manager() -> OAuthManager:
    if oauth_manager is None:
        raise HTTPException(status_code=500, detail="OAuth manager not initialized")
    return oauth_manager


def get_huawei_client() -> HuaweiClient:
    if huawei_client is None:
        raise HTTPException(status_code=500, detail="Huawei client not initialized")
    return huawei_client


# --- Health Check ---


@app.get("/api/v1/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    client = get_huawei_client()
    is_authenticated = (
        await oauth_manager.is_authenticated() if oauth_manager else False
    )

    return HealthCheckResponse(
        status="ok", version=settings.app_version, huawei_api_connected=is_authenticated
    )


# --- Import and include route modules ---

from .routes import (
    auth,
    heart_rate,
    sleep,
    spo2,
    steps,
    stress,
    temperature,
    ecg,
    workouts,
    summary,
)

# All health-data routers require a valid Bearer api_token (fail-closed, F-01).
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(
    heart_rate.router,
    prefix="/api/v1",
    tags=["Heart Rate"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    sleep.router,
    prefix="/api/v1",
    tags=["Sleep"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    spo2.router,
    prefix="/api/v1",
    tags=["SpO2"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    steps.router,
    prefix="/api/v1",
    tags=["Steps"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    stress.router,
    prefix="/api/v1",
    tags=["Stress"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    temperature.router,
    prefix="/api/v1",
    tags=["Temperature"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    ecg.router, prefix="/api/v1", tags=["ECG"], dependencies=[Depends(verify_api_token)]
)
app.include_router(
    workouts.router,
    prefix="/api/v1",
    tags=["Workouts"],
    dependencies=[Depends(verify_api_token)],
)
app.include_router(
    summary.router,
    prefix="/api/v1",
    tags=["Summary"],
    dependencies=[Depends(verify_api_token)],
)


# --- Error handlers ---


@app.exception_handler(OAuthError)
async def oauth_error_handler(request, exc: OAuthError):
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=401, content={"error": str(exc), "code": exc.code})


@app.exception_handler(HuaweiAPIError)
async def huawei_api_error_handler(request, exc: HuaweiAPIError):
    from fastapi.responses import JSONResponse

    status_code = exc.status_code or 500
    return JSONResponse(
        status_code=status_code, content={"error": str(exc), "code": exc.error_code}
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
