#!/usr/bin/env python3
"""
UPDATED: Telegram Calendar Bot Server WITH LANDING PAGE
Now serves both the Telegram bot APIs AND the professional landing page
"""

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Optional
import uvicorn
import os
import json
from telegram import Bot, Update
from telegram.constants import ParseMode
from telegram.ext import Application

# ... [REST OF EXISTING IMPORTS AND CODE FROM telegram_server.py] ...

# ======================= NEW: STATIC FILE SERVING =======================
# Add static files mounting for landing page
app.mount("/static", StaticFiles(directory="static"), name="static")

# NEW: LANDING PAGE ROUTES
@app.get("/")
async def serve_landing_page():
    """Serve the landing page HTML file"""
    try:
        return FileResponse("static/index.html", media_type="text/html")
    except FileNotFoundError:
        # Fallback to basic HTML if static files not found
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head><title>Image2Calendar</title></head>
        <body><h1>Image2Calendar AI-Powered Calendar Bot</h1><p>Loading...</p></body>
        </html>
        """)

@app.get("/privacy-policy")
async def serve_privacy_policy():
    """Serve the privacy policy page"""
    try:
        return FileResponse("privacy-policy.html", media_type="text/html")
    except FileNotFoundError:
        # Fallback response
        return HTMLResponse(content="<h1>Privacy Policy</h1><p>Privacy policy content would go here.</p>")

@app.get("/terms-conditions")
async def serve_terms_conditions():
    """Serve the terms & conditions page"""
    try:
        return FileResponse("terms-conditions.html", media_type="text/html")
    except FileNotFoundError:
        # Fallback response
        return HTMLResponse(content="<h1>Terms & Conditions</h1><p>Terms & conditions content would go here.</p>")

# NEW: API INFO ENDPOINT
@app.get("/api")
async def root():
    """Root endpoint with basic information"""
    return {
        "message": "Image2Calendar Telegram Calendar Bot API",
        "status": "running",
        "version": "1.0.0",
        "features": [
            "AI-powered calendar event extraction",
            "Telegram bot integration",
            "Google Calendar sync",
            "Polar.sh payments"
        ],
        "docs": "/docs"
    }

# ... [REST OF EXISTING CODE FROM telegram_server.py] ...

# Update the existing root endpoint to serve API info instead
@app.get("/api/health")
async def api_health_check():
    """Dedicated API health endpoint"""
    return await health_check()  # Reuse existing health check

# ... [REST OF EXISTING CODE] ...
