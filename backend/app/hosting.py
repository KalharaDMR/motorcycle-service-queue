"""Serve the built web application alongside the API for hosted deployments."""

from pathlib import Path

from fastapi.staticfiles import StaticFiles

from app.main import app

web_directory = Path(__file__).resolve().parent.parent / "web"
app.mount("/", StaticFiles(directory=web_directory, html=True), name="web")
