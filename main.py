"""
WhatsApp Calendar Bot - Main FastAPI Application

A production-ready WhatsApp bot that extracts calendar events from images
and adds them to users' Google Calendars.

Features:
- WhatsApp Business API integration
- Google Gemini AI for image processing
- Google Calendar OAuth integration
- Polar.sh payment processing
- Supabase database with encryption
- Comprehensive message templates
- Usage tracking and limits
- Rate limiting and error handling
"""

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Optional
import uvicorn
import os
import json
from dotenv import load_dotenv

# Import our modules
from whatsapp_bot import whatsapp_bot
from telegram_bot import telegram_bot
from google_calendar import calendar_manager
from payment_handler import payment_handler
from database import db
from scheduler import usage_scheduler

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="WhatsApp Calendar Bot",
    description="AI-powered WhatsApp bot for calendar event extraction",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for the landing page
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def serve_landing_page():
    """Serve the landing page HTML file"""
    return FileResponse("static/index.html", media_type="text/html")

@app.get("/api")
async def root():
    """Root endpoint with basic information"""
    return {
        "message": "WhatsApp Calendar Bot API",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/privacy-policy")
async def serve_privacy_policy():
    """Serve the privacy policy page"""
    return FileResponse("privacy-policy.html", media_type="text/html")

@app.get("/terms-conditions")
async def serve_terms_conditions():
    """Serve the terms & conditions page"""
    return FileResponse("terms-conditions.html", media_type="text/html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Basic health checks
        health_status = {
            "status": "healthy",
            "database": "unknown",
            "whatsapp": "unknown",
            "gemini": "unknown",
            "calendar": "unknown"
        }

        # Check environment variables
        required_env_vars = [
            "ENCRYPTION_KEY",  # Firebase uses this
            "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_ACCESS_TOKEN", "WHATSAPP_PHONE_NUMBER_ID",
            "GOOGLE_GEMINI_API_KEY", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET",
            "POLAR_ACCESS_TOKEN", "POLAR_WEBHOOK_SECRET"
        ]

        # Check Firebase configuration
        firebase_configured = (
            os.getenv("FIREBASE_CREDENTIALS_PATH") or
            (os.getenv("FIREBASE_PROJECT_ID") and os.getenv("FIREBASE_PRIVATE_KEY"))
        )

        missing_vars = [var for var in required_env_vars if not os.getenv(var)]
        if missing_vars or not firebase_configured:
            health_status["status"] = "unhealthy"
            if missing_vars:
                health_status["missing_env_vars"] = missing_vars
            if not firebase_configured:
                health_status["firebase_not_configured"] = True

        # Check Firebase connectivity
        try:
            # Try to access Firebase (this will initialize it if needed)
            test_user = await db.create_user("+1234567890")
            if test_user:
                health_status["database"] = "healthy"
            else:
                health_status["database"] = "error"
                health_status["status"] = "unhealthy"
        except Exception as e:
            health_status["database"] = "error"
            health_status["database_error"] = str(e)
            health_status["status"] = "unhealthy"

        # Check scheduler status
        health_status["scheduler"] = "running" if usage_scheduler.is_running else "stopped"
        if usage_scheduler.is_running:
            health_status["scheduler_jobs"] = len(usage_scheduler.scheduler.get_jobs())
        else:
            health_status["status"] = "unhealthy"

        return health_status

    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

# WhatsApp Webhook Endpoints
@app.get("/webhook/whatsapp")
async def verify_whatsapp_webhook(
    mode: str = Query(..., alias="hub.mode"),
    token: str = Query(..., alias="hub.verify_token"),
    challenge: str = Query(..., alias="hub.challenge")
):
    """Verify WhatsApp webhook"""
    try:
        result = whatsapp_bot.verify_webhook(mode, token, challenge)
        if result:
            return HTMLResponse(content=result)
        else:
            raise HTTPException(status_code=403, detail="Forbidden")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhook/whatsapp")
async def handle_whatsapp_webhook(request: Request):
    """Handle incoming WhatsApp messages"""
    try:
        # Get the raw request body for signature verification
        body = await request.body()
        data = json.loads(body)

        # Verify webhook signature if needed
        # (WhatsApp recommends signature verification for production)

        # Process the message
        result = await whatsapp_bot.process_message(data)

        if result["success"]:
            return {"status": "ok"}
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Unknown error"))

    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        print(f"Error processing WhatsApp webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Google OAuth Endpoints
@app.get("/auth/google")
async def google_oauth_start(whatsapp_number: str):
    """Start Google OAuth flow"""
    try:
        auth_url = calendar_manager.create_oauth_flow(whatsapp_number)
        return RedirectResponse(url=auth_url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/auth/google/callback")
async def google_oauth_callback(code: str, state: str):
    """Handle Google OAuth callback"""
    try:
        # Determine if this is a WhatsApp or Telegram user
        user_id = state
        is_whatsapp_user = False
        is_telegram_user = False

        # Check if state looks like a WhatsApp number (starts with +)
        if state.startswith('+'):
            is_whatsapp_user = True
        # Check if state looks like a Telegram state (our custom format)
        elif len(state) > 10 and not state.startswith('+'):
            is_telegram_user = True

        # Exchange code for tokens
        success = await calendar_manager.handle_oauth_callback(code, user_id)

        if success:
            if is_whatsapp_user:
                # WhatsApp user success page
                success_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Calendar Connected</title>
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <style>
                        body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                        .success {{ color: #28a745; }}
                        .container {{ max-width: 600px; margin: 0 auto; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h1 class="success">✅ Calendar Connected!</h1>
                        <p>Your Google Calendar has been successfully connected to Calendar Bot.</p>
                        <p>You can now send calendar images via WhatsApp to extract and add events.</p>
                        <p><strong>Next steps:</strong></p>
                        <ul style="text-align: left; display: inline-block;">
                            <li>Return to WhatsApp</li>
                            <li>Send a calendar image to get started</li>
                            <li>The bot will extract events and add them to your calendar</li>
                        </ul>
                    </div>
                </body>
                </html>
                """
            else:
                # Telegram user success page
                success_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Calendar Connected</title>
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <style>
                        body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                        .success {{ color: #28a745; }}
                        .container {{ max-width: 600px; margin: 0 auto; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h1 class="success">✅ Calendar Connected!</h1>
                        <p>Your Google Calendar has been successfully connected to the Telegram Calendar Bot.</p>
                        <p>You can now send calendar images to extract and add events.</p>
                        <p><strong>Next steps:</strong></p>
                        <ul style="text-align: left; display: inline-block;">
                            <li>Return to Telegram</li>
                            <li>Send a calendar image to get started</li>
                            <li>The bot will extract events and add them to your calendar</li>
                        </ul>
                    </div>
                </body>
                </html>
                """

            return HTMLResponse(content=success_html)
        else:
            raise HTTPException(status_code=500, detail="Failed to connect calendar")

    except Exception as e:
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Connection Failed</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                .error {{ color: #dc3545; }}
                .container {{ max-width: 600px; margin: 0 auto; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="error">❌ Connection Failed</h1>
                <p>There was an error connecting your Google Calendar.</p>
                <p>Error: {str(e)}</p>
                <p>Please try again or contact support if the problem persists.</p>
            </div>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html)

# Payment Endpoints
@app.post("/webhook/payment")
async def handle_payment_webhook(request: Request):
    """Handle Polar.sh payment webhooks"""
    try:
        # Get headers and body
        headers = dict(request.headers)
        body = await request.body()
        data = json.loads(body)

        # Verify webhook signature
        signature = headers.get("polar-signature")
        if not payment_handler.verify_webhook_signature(body.decode(), signature):
            raise HTTPException(status_code=401, detail="Invalid signature")

        # Process webhook
        result = await payment_handler.process_webhook(data)

        if result["success"]:
            return {"status": "ok", "message": result.get("message", "Processed")}
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Processing error"))

    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        print(f"Error processing payment webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/payment/success")
async def payment_success():
    """Payment success page"""
    success_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Payment Successful</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
            .success { color: #28a745; }
            .container { max-width: 600px; margin: 0 auto; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 class="success">🎉 Payment Successful!</h1>
            <p>Thank you for subscribing to Calendar Bot Premium!</p>
            <p>Your subscription has been activated and you should receive a confirmation message on WhatsApp.</p>
            <p><strong>What's next:</strong></p>
            <ul style="text-align: left; display: inline-block;">
                <li>Connect your Google Calendar (if not already done)</li>
                <li>Send calendar images via WhatsApp</li>
                <li>Extract events automatically</li>
            </ul>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=success_html)

# Utility Endpoints
@app.get("/user/{whatsapp_number}")
async def get_user_info(whatsapp_number: str):
    """Get user information (for debugging)"""
    try:
        user = await db.get_user_by_whatsapp(whatsapp_number)
        if user:
            # Remove sensitive information
            safe_user = {k: v for k, v in user.items() if k not in ['polar_customer_id', 'polar_subscription_id']}
            return safe_user
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/user/{whatsapp_number}/calendar-status")
async def get_calendar_status(whatsapp_number: str):
    """Get user's calendar connection status"""
    try:
        tokens = await db.get_calendar_tokens(whatsapp_number)
        return {
            "calendar_connected": tokens is not None,
            "has_valid_tokens": bool(tokens)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_application_stats():
    """Get basic application statistics"""
    try:
        # This would require additional database queries to get real stats
        # For now, return basic info
        return {
            "status": "running",
            "version": "1.0.0",
            "features": [
                "WhatsApp integration",
                "Google Gemini AI processing",
                "Google Calendar integration",
                "Polar.sh payments",
                "Firebase Firestore database",
                "Automatic usage reset scheduler"
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Scheduler Testing Endpoints (for development only)
@app.post("/admin/reset-daily-usage")
async def manual_reset_daily_usage():
    """Manually trigger daily usage reset (for testing)"""
    try:
        success = await usage_scheduler.manual_reset_daily_usage()
        return {
            "success": success,
            "message": "Daily usage reset completed" if success else "Daily usage reset failed"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/reset-monthly-usage")
async def manual_reset_monthly_usage():
    """Manually trigger monthly usage reset check (for testing)"""
    try:
        result = await usage_scheduler.manual_reset_monthly_usage()
        return {
            "success": True,
            "users_reset": result.get("users_reset", 0),
            "message": f"Monthly usage reset check completed for {result.get('users_reset', 0)} users"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/scheduler-status")
async def get_scheduler_status():
    """Get scheduler status and job information"""
    try:
        jobs = []
        if usage_scheduler.is_running:
            for job in usage_scheduler.scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                })

        return {
            "scheduler_running": usage_scheduler.is_running,
            "jobs_count": len(jobs),
            "jobs": jobs
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Error Handlers
@app.exception_handler(500)
async def internal_server_error(request, exc):
    """Handle 500 errors"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "Something went wrong. Please try again later."
        }
    )

@app.exception_handler(404)
async def not_found_error(request, exc):
    """Handle 404 errors"""
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not found",
            "message": "The requested resource was not found."
        }
    )

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Run startup tasks"""
    print("🚀 Starting WhatsApp Calendar Bot...")

    # Validate required environment variables
    required_vars = [
        "ENCRYPTION_KEY",  # Firebase uses this
        "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_ACCESS_TOKEN", "WHATSAPP_PHONE_NUMBER_ID",
        "GOOGLE_GEMINI_API_KEY", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET",
        "POLAR_ACCESS_TOKEN", "POLAR_WEBHOOK_SECRET"
    ]

    # Check Firebase configuration (either service account or environment variables)
    firebase_configured = (
        os.getenv("FIREBASE_CREDENTIALS_PATH") or
        (os.getenv("FIREBASE_PROJECT_ID") and os.getenv("FIREBASE_PRIVATE_KEY"))
    )

    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars or not firebase_configured:
        if missing_vars:
            print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        if not firebase_configured:
            print("❌ Firebase not configured - set FIREBASE_CREDENTIALS_PATH or Firebase environment variables")
        print("Please check your .env file and ensure all required variables are set.")
    else:
        print("✅ All required environment variables are set.")

    # Start the usage reset scheduler
    try:
        usage_scheduler.start()
        print("✅ Usage reset scheduler started")
    except Exception as e:
        print(f"⚠️  Failed to start usage scheduler: {e}")

    print("📱 WhatsApp Calendar Bot is ready!")

@app.on_event("shutdown")
async def shutdown_event():
    """Run shutdown tasks"""
    print("🛑 Shutting down WhatsApp Calendar Bot...")

if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")

    # Run the application
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "False").lower() == "true",
        log_level="info"
    )
