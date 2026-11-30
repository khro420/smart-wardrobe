"""Smart Wardrobe FastAPI modular-monolith entry point."""

from contextlib import asynccontextmanager

from app.infrastructure.environment import load_local_environment

# Load backend/.env before modules read their configuration at import time.
load_local_environment()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import account_routes, garment_processing_routes, health_routes, media_routes, recommendation_routes, visualisation_routes, wardrobe_routes
from app.api import chat_history_routes, activity_routes, outfit_review_routes
from app.api import outfit_review_pilot_routes
from app.api import outfit_review_active_routes
from app.api import student1_desktop_experiment_routes
from app.development.student1_desktop_experiment import request_barrier
from app.infrastructure.persistence.postgresql_repository import initialise_database
from app.infrastructure.workflow_runtime import configure_local_workflow
from app.application.garment_processing.processing_job_service import recover_interrupted_jobs
from app.application.visualisation.outfit_visualisation_service import recover_interrupted_visualisations
from app.application.visualisation.group_visualisation_service import recover_interrupted_groups


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_local_workflow()
    initialise_database()
    recover_interrupted_jobs()
    recover_interrupted_visualisations()
    recover_interrupted_groups()
    yield


app = FastAPI(
    title="Smart Wardrobe API",
    version="3.0.0",
    description="Processing, digital wardrobe, protected media and outfit visualisation API.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-User-Id", "X-Wardrobe-Profile-Id"],
)
app.middleware('http')(request_barrier)
app.include_router(health_routes.router)
app.include_router(account_routes.router, prefix="/api/v1")
app.include_router(media_routes.router, prefix="/api/v1")
app.include_router(garment_processing_routes.router, prefix="/api/v1")
app.include_router(wardrobe_routes.router, prefix="/api/v1")
app.include_router(recommendation_routes.router, prefix="/api/v1")
app.include_router(chat_history_routes.router, prefix="/api/v1")
app.include_router(visualisation_routes.router, prefix="/api/v1")
app.include_router(activity_routes.router, prefix="/api/v1")
app.include_router(outfit_review_routes.router, prefix="/api/v1")
app.include_router(outfit_review_pilot_routes.router, prefix="/api/v1")
app.include_router(outfit_review_active_routes.router, prefix="/api/v1")
app.include_router(student1_desktop_experiment_routes.router, prefix="/api/v1")
