"""Expose the existing API under its public Vercel prefix, including Swagger."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.main import app as fraud_api

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

allowed_origins = [
    origin.strip()
    for origin in (
        os.getenv("CORS_ALLOWED_ORIGINS")
        or os.getenv("CLIENT_ORIGIN")
        or "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5500,http://127.0.0.1:5500"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.mount("/fastapi", fraud_api)
# Support direct function URLs as well as the public rewrite.
app.mount("/api/fastapi", fraud_api)

