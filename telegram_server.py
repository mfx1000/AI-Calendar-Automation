#!/usr/bin/env python3
"""
Telegram-Only Calendar Bot Server

This is a clean, standalone FastAPI server that only handles Telegram bot OAuth callbacks.
No WhatsApp dependencies or imports.

Usage:
    python telegram_server.py
"""

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse, FileResponse
from typing import Optional
import uvicorn
import os
from dotenv import load_dotenv
import asyncio
import json
from telegram import Bot, Update
from telegram.constants import ParseMode
from telegram.ext import Application

# Load environment variables FIRST
load_dotenv()

# Import only the necessary modules for Telegram
# from database import db  # Lazy import to avoid initialization issues
# from scheduler import usage_scheduler  # Lazy import to avoid initialization issues
# from google_calendar import calendar_manager  # Lazy import to avoid initialization issues
# from payment_handler import payment_handler  # Lazy import to avoid initialization issues
# from telegram_bot import TelegramCalendarBot  # Lazy import to avoid initialization issues

# Lazy import functions to avoid module-level initialization
def get_db():
    from database import get_db_instance
    return get_db_instance()

def get_usage_scheduler():
    from scheduler import usage_scheduler
    return usage_scheduler

def get_calendar_manager():
    from google_calendar import calendar_manager
    return calendar_manager

def get_payment_handler():
    from payment_handler import get_payment_handler_instance
    return get_payment_handler_instance()

def get_telegram_bot_class():
    from telegram_bot import TelegramCalendarBot
    return TelegramCalendarBot

# Initialize Telegram bot for sending success messages
telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
telegram_bot = Bot(token=telegram_bot_token) if telegram_bot_token else None

async def send_calendar_success_message(user_id: str):
    """Send calendar connection success message to Telegram user"""
    try:
        if not telegram_bot:
            print(f"⚠️  Telegram bot not initialized - cannot send success message to {user_id}")
            return False

        # Extract numeric user ID from telegram ID (remove 'tg_' prefix if present)
        chat_id = user_id.replace('tg_', '')

        # Validate chat_id is numeric
        try:
            chat_id_int = int(chat_id)
        except ValueError:
            print(f"❌ Invalid chat_id format: {chat_id} (from user_id: {user_id})")
            return False

        # Validate chat ID format (prevent fake/test IDs)
        if not await _is_valid_chat_id_server(chat_id_int):
            print(f"❌ Invalid chat ID detected: {chat_id} (from user_id: {user_id})")
            return False

        print(f"📤 Attempting to send success message to chat_id: {chat_id}")

        success_message = """✅ Google Calendar connected successfully!

🎉 Your Google Calendar has been linked to the bot. You can now send calendar images and the extracted events will be automatically added to your calendar.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help"""

        # Send message without markdown first to avoid parsing issues
        message_result = await telegram_bot.send_message(
            chat_id=chat_id,
            text=success_message,
            disable_web_page_preview=True
        )

        if message_result:
            print(f"✅ Success message sent to user {user_id} (message_id: {message_result.message_id})")
            return True
        else:
            print(f"❌ Message result was None for user {user_id}")
            return False

    except Exception as e:
        print(f"❌ Failed to send success message to {user_id}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def _is_valid_chat_id_server(chat_id: int) -> bool:
    """Check if a chat ID is valid (not a fake test ID) - server version"""
    try:
        # Basic validation: check if it's a reasonable numeric value
        # Telegram chat IDs are typically 9-10 digits for users
        if not isinstance(chat_id, int) or chat_id <= 0:
            return False

        # Convert to string for length check
        chat_id_str = str(abs(chat_id))

        # Telegram user chat IDs are usually 9-10 digits
        # Group chat IDs are negative and longer
        # Channel IDs are negative and longer
        if len(chat_id_str) < 8:  # Too short for real Telegram IDs
            print(f"⚠️  Suspiciously short chat ID: {chat_id}")
            return False

        if len(chat_id_str) > 15:  # Too long for real Telegram IDs
            print(f"⚠️  Suspiciously long chat ID: {chat_id}")
            return False

        # Check for obviously fake patterns (like sequential numbers)
        # This helps catch test data like 12345, 123456, etc.
        fake_patterns = ['12345', '123456', '123456789', '987654321', '111111', '222222', '333333', '444444', '555555', '666666', '777777', '888888', '999999']
        if chat_id_str in fake_patterns:
            print(f"⚠️  Obviously fake chat ID detected: {chat_id}")
            return False

        return True

    except Exception as e:
        print(f"❌ Error validating chat ID {chat_id}: {e}")
        return False

# Initialize FastAPI app
app = FastAPI(
    title="Telegram Calendar Bot",
    description="Telegram-only calendar bot with Google Calendar integration",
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

# Mount static files directory
from fastapi.staticfiles import StaticFiles
import os

# Ensure static directory exists
if not os.path.exists('static'):
    os.makedirs('static')

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """Serve the landing page"""
    try:
        # Read and return the landing page HTML
        with open('static/index.html', 'r', encoding='utf-8') as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    except FileNotFoundError:
        # Fallback HTML if file not found
        fallback_html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Image2Calendar - Loading...</title>
            <style>
                body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                .error { color: #dc3545; }
            </style>
        </head>
        <body>
            <h1>🚀 Image2Calendar</h1>
            <p>Looks like we're still setting things up! Please come back in a moment.</p>
            <p>In the meantime, you can start using our bot at <a href="https://t.me/pic2calendar_bot">@pic2calendar_bot</a></p>
        </body>
        </html>
        """
        return HTMLResponse(content=fallback_html)

@app.get("/api-info")
async def api_info():
    """API information endpoint"""
    return {
        "message": "Telegram Calendar Bot API",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs",
        "landing_page": "Visit / for the full website"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Basic health checks
        health_status = {
            "status": "healthy",
            "database": "unknown",
            "telegram": "unknown",
            "calendar": "unknown",
            "scheduler": "unknown"
        }

        # Check required environment variables for Telegram
        required_vars = [
            "TELEGRAM_BOT_TOKEN",
            "ENCRYPTION_KEY",
            "GOOGLE_GEMINI_API_KEY",
            "GOOGLE_CLIENT_ID",
            "GOOGLE_CLIENT_SECRET"
        ]

        # Check Firebase configuration (more flexible check)
        firebase_configured = (
            os.path.exists(os.getenv("FIREBASE_CREDENTIALS_PATH", "")) or
            (os.getenv("FIREBASE_PROJECT_ID") and os.getenv("FIREBASE_PRIVATE_KEY")) or
            os.getenv("FIREBASE_PROJECT_ID")  # At minimum, project ID should be available
        )

        missing_vars = [var for var in required_vars if not os.getenv(var)]
        if missing_vars:
            health_status["status"] = "unhealthy"
            health_status["missing_env_vars"] = missing_vars

        # Firebase status
        if firebase_configured:
            health_status["firebase_configured"] = True
        else:
            health_status["firebase_configured"] = False
            health_status["status"] = "unhealthy"

        # Check Firebase connectivity
        try:
            db_instance = get_db()
            test_user = await db_instance.create_user("health_check", "telegram")
            if test_user:
                health_status["database"] = "healthy"
            else:
                health_status["database"] = "error"
                health_status["status"] = "unhealthy"
        except Exception as e:
            health_status["database"] = "error"
            health_status["database_error"] = str(e)
            health_status["status"] = "unhealthy"

        # Check Telegram bot connectivity
        try:
            if telegram_bot_token:
                import requests
                api_url = f"https://api.telegram.org/bot{telegram_bot_token}/getMe"
                response = requests.get(api_url, timeout=5)
                if response.status_code == 200:
                    result = response.json()
                    if result.get("ok"):
                        health_status["telegram"] = "healthy"
                    else:
                        health_status["telegram"] = "error"
                else:
                    health_status["telegram"] = "error"
            else:
                health_status["telegram"] = "not_configured"
        except Exception as e:
            health_status["telegram"] = "error"
            health_status["telegram_error"] = str(e)

        # Check Google Calendar API
        try:
            # Simple check if calendar_manager can be imported and initialized
            calendar_manager_instance = get_calendar_manager()
            if hasattr(calendar_manager_instance, 'calendar_service'):
                health_status["calendar"] = "healthy"
            else:
                health_status["calendar"] = "not_initialized"
        except Exception as e:
            health_status["calendar"] = "error"
            health_status["calendar_error"] = str(e)

        # Check scheduler status
        usage_scheduler_instance = get_usage_scheduler()
        health_status["scheduler"] = "running" if usage_scheduler_instance.is_running else "stopped"
        if not usage_scheduler_instance.is_running:
            health_status["status"] = "unhealthy"

        return health_status

    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.get("/auth/google/callback")
async def google_oauth_callback(code: str = None, state: str = None, error: str = None):
    """Handle Google OAuth callback for Telegram users"""
    try:
        # Handle OAuth errors
        if error:
            print(f"❌ OAuth error: {error}")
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
                    <p>OAuth error: {error}</p>
                    <p>Please try again from Telegram.</p>
                </div>
            </body>
            </html>
            """
            return HTMLResponse(content=error_html)

        if not code or not state:
            print("❌ Missing code or state parameter")
            raise HTTPException(status_code=400, detail="Missing required parameters")

        # For Telegram-only server, we assume all users are Telegram users
        user_id = state

        print(f"🔑 Processing OAuth callback for Telegram user: {user_id}")
        print(f"   Code: {code[:20]}...")
        print(f"   State: {state}")

        # Exchange code for tokens
        print(f"🔄 Calling OAuth callback handler...")
        calendar_manager_instance = get_calendar_manager()
        success = await calendar_manager_instance.handle_oauth_callback(code, user_id, state)

        print(f"📊 OAuth callback result: {success}")

        if success:
            print(f"✅ OAuth successful for Telegram user: {user_id}")

            # Verify the tokens were actually stored
            print(f"🔍 Verifying token storage...")
            db_instance = get_db()
            stored_tokens = await db_instance.get_calendar_tokens(user_id)
            if stored_tokens:
                print(f"✅ Token verification successful - calendar connected!")

                # Send success message to Telegram bot automatically
                message_sent = await send_calendar_success_message(user_id)
                if message_sent:
                    print(f"✅ Calendar connection success message queued for delivery to {user_id}")
                else:
                    print(f"⚠️  Failed to queue success message for {user_id}, but OAuth was successful")

            else:
                print(f"❌ Token verification failed - tokens not found after storage")
                raise HTTPException(status_code=500, detail="Tokens not stored correctly")

            # Telegram user success page
            success_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Calendar Connected!</title>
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
                    <p>You can now send calendar images to extract and add events automatically.</p>
                    <p><strong>Next steps:</strong></p>
                    <ul style="text-align: left; display: inline-block;">
                        <li>Return to Telegram</li>
                        <li>Send a calendar image to get started</li>
                        <li>The bot will extract events and add them to your calendar</li>
                    </ul>
                    <p style="margin-top: 30px;">
                        <strong>💡 Tip:</strong> If you still see a connection prompt in Telegram, please wait a moment and try again.
                        The connection may take a few seconds to sync.
                    </p>
                </div>
            </body>
            </html>
            """
            return HTMLResponse(content=success_html)
        else:
            print(f"❌ OAuth failed for Telegram user: {user_id}")
            raise HTTPException(status_code=500, detail="Failed to connect calendar")

    except Exception as e:
        print(f"❌ OAuth callback error for {state}: {e}")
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
                <p>Please try again from Telegram.</p>
            </div>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html)

@app.get("/user/{user_id}/calendar-status")
async def get_calendar_status(user_id: str):
    """Get user's calendar connection status"""
    try:
        db_instance = get_db()
        tokens = await db_instance.get_calendar_tokens(user_id)
        return {
            "calendar_connected": tokens is not None,
            "has_valid_tokens": bool(tokens)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/debug-calendar-save")
async def debug_calendar_save(data: dict):
    """Debug calendar token saving"""
    user_id = data["user_id"]
    tokens = data["tokens"]

    print(f"🔍 Debug: Saving calendar for user {user_id}")
    print(f"🔍 Debug: Tokens keys: {list(tokens.keys())}")

    db_instance = get_db()
    success = await db_instance.connect_calendar(user_id, tokens)
    print(f"🔍 Debug: Save result: {success}")

    # Check if saved
    saved_tokens = await db_instance.get_calendar_tokens(user_id)
    print(f"🔍 Debug: Retrieved tokens: {saved_tokens is not None}")

    return {
        "success": success,
        "has_saved_tokens": saved_tokens is not None,
        "saved_token_keys": list(saved_tokens.keys()) if saved_tokens else None
    }

@app.post("/test/send-success-message/{user_id}")
async def test_send_success_message(user_id: str):
    """Test endpoint to send success message to a user"""
    try:
        print(f"🧪 Testing success message send to user: {user_id}")

        # Check if telegram_bot is initialized
        if not telegram_bot:
            return {
                "success": False,
                "error": "Telegram bot not initialized",
                "bot_token_available": bool(os.getenv("TELEGRAM_BOT_TOKEN"))
            }

        # Send the message
        message_sent = await send_calendar_success_message(user_id)

        return {
            "success": message_sent,
            "user_id": user_id,
            "message": "Success message sent" if message_sent else "Failed to send message"
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "user_id": user_id
        }

# Admin endpoints for manual usage reset and monitoring
@app.post("/admin/reset-daily-usage")
async def manual_reset_daily_usage():
    """Manually trigger daily usage reset (for testing)"""
    try:
        usage_scheduler_instance = get_usage_scheduler()
        success = await usage_scheduler_instance.manual_reset_daily_usage()
        return {
            "success": success,
            "message": "Daily usage reset completed" if success else "Daily usage reset failed"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Error during daily usage reset"
        }

@app.post("/admin/reset-monthly-usage")
async def manual_reset_monthly_usage():
    """Manually trigger monthly usage reset check (for testing)"""
    try:
        usage_scheduler_instance = get_usage_scheduler()
        result = await usage_scheduler_instance.manual_reset_monthly_usage()
        return {
            "success": True,
            "users_reset": result.get("users_reset", 0),
            "message": f"Monthly usage reset check completed for {result.get('users_reset', 0)} users"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Error during monthly usage reset"
        }

@app.get("/admin/scheduler-status")
async def get_scheduler_status():
    """Get scheduler status and job information"""
    try:
        jobs = []
        usage_scheduler_instance = get_usage_scheduler()
        if usage_scheduler_instance.is_running:
            for job in usage_scheduler_instance.scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                })

        return {
            "scheduler_running": usage_scheduler_instance.is_running,
            "jobs_count": len(jobs),
            "jobs": jobs,
            "message": "Scheduler status retrieved successfully"
        }
    except Exception as e:
        return {
            "scheduler_running": False,
            "jobs_count": 0,
            "jobs": [],
            "error": str(e),
            "message": "Error retrieving scheduler status"
        }

@app.get("/privacy-policy")
async def serve_privacy_policy():
    """Serve the privacy policy page"""
    try:
        return FileResponse("privacy-policy.html", media_type="text/html")
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Privacy Policy</h1><p>Privacy policy content would go here.</p>")

@app.get("/terms-conditions")
async def serve_terms_conditions():
    """Serve the terms & conditions page"""
    try:
        return FileResponse("terms-conditions.html", media_type="text/html")
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Terms & Conditions</h1><p>Terms & conditions content would go here.</p>")

@app.get("/api")
async def api_info():
    """API information endpoint"""
    return {
        "message": "Image2Calendar Telegram Bot API",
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

@app.get("/stats")
async def get_application_stats():
    """Get basic application statistics"""
    try:
        # This would require additional database queries to get real stats
        # For now, return basic info
        usage_scheduler_instance = get_usage_scheduler()
        return {
            "status": "running",
            "version": "1.0.0",
            "service": "telegram-calendar-bot",
            "features": [
                "Telegram bot integration",
                "Google Calendar OAuth",
                "Firebase Firestore database",
                "Automatic usage reset scheduler",
                "Usage tracking and limits",
                "Calendar image processing",
                "Polar.sh payment integration"
            ],
            "scheduler_active": usage_scheduler_instance.is_running,
            "message": "Application stats retrieved successfully"
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "message": "Error retrieving application stats"
        }

# Payment Webhook Endpoints
@app.post("/webhooks/polar")
async def polar_webhook(request: Request):
    """Handle Polar.sh webhooks for payment events"""
    import json

    try:
        # Get raw body for signature verification
        body = await request.body()
        payload = body.decode('utf-8')

        # Get signature from headers
        signature = request.headers.get('Polar-Signature-256')

        # Enforce signature verification (Production Only)
        if not signature:
            print("❌ Missing Polar-Signature-256 header")
            raise HTTPException(status_code=400, detail="Missing signature header")

        # Verify webhook signature
        if not payment_handler.verify_webhook_signature(payload, signature):
            print("❌ Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid signature")

        # Parse webhook data
        webhook_data = json.loads(payload)

        print(f"📥 Received Polar webhook: {webhook_data.get('type', 'unknown')}")

        # Process webhook (only handle essential events)
        event_type = webhook_data.get('type', 'unknown')

        # Only process critical payment events to reduce server load
        critical_events = ['order.paid', 'subscription.active', 'subscription.canceled']

        if event_type in critical_events:
            payment_handler_instance = get_payment_handler()
            result = await payment_handler_instance.process_webhook(webhook_data)

            if result["success"]:
                print(f"✅ Webhook processed successfully: {result['message']}")
                return {"status": "success", "message": result["message"]}
            else:
                print(f"❌ Webhook processing failed: {result['error']}")
                raise HTTPException(status_code=500, detail=result["error"])
        else:
            # Acknowledge other events but don't process them
            print(f"📋 Webhook received ({event_type}) - acknowledged but not processed")
            return {"status": "acknowledged", "event": event_type}

    except json.JSONDecodeError:
        print("❌ Invalid JSON in webhook payload")
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    except Exception as e:
        print(f"❌ Webhook processing error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/webhooks/polar")
async def polar_webhook_get():
    """Polar.sh webhook verification endpoint (GET requests)"""
    return {"status": "webhook endpoint active", "service": "telegram-calendar-bot"}

# Global bot instance for webhook processing
bot_instance = None

async def get_bot_instance():
    """CRITICAL FIX: Proper bot initialization for python-telegram-bot v20+"""

    global bot_instance

    # Check if existing instance is valid first
    if bot_instance is not None:
        try:
            # Check if bot instance and application exist
            if (bot_instance and
                hasattr(bot_instance, 'application') and
                bot_instance.application and
                hasattr(bot_instance.application, 'bot') and
                bot_instance.application.bot):

                # Check if the bot is properly initialized
                if (hasattr(bot_instance.application.bot, '_initialized') and
                    bot_instance.application.bot._initialized):
                    print("✅ Bot instance is valid and ready")
                    return bot_instance

        except Exception as e:
            print(f"⚠️  Bot instance validation failed: {e}")
            pass

        # If we get here, instance is invalid
        print("🔄 Existing bot instance is invalid, creating new one...")
        bot_instance = None

    # Create new instance with proper initialization
    try:
        print("🔄 Creating new bot instance...")
        TelegramCalendarBot_class = get_telegram_bot_class()
        bot_instance = TelegramCalendarBot_class()

        if not bot_instance or not hasattr(bot_instance, 'application'):
            print("❌ Bot instance creation failed - no application")
            return None

        # Initialize the application first
        print("🔧 Initializing application...")
        await bot_instance.application.initialize()

        # Get the bot from the application and initialize it
        if (hasattr(bot_instance.application, 'bot') and
            bot_instance.application.bot):

            print("🔧 Initializing bot...")
            # Initialize the bot instance
            await bot_instance.application.bot.initialize()

            # Verify bot is properly initialized
            if (hasattr(bot_instance.application.bot, '_initialized') and
                bot_instance.application.bot._initialized):
                print("✅ Bot and application initialized successfully")
                return bot_instance
            else:
                print("❌ Bot initialization flag not set after initialization")
                return None
        else:
            print("❌ Bot not accessible after application initialization")
            return None

    except Exception as e:
        print(f"❌ Bot creation/initialization error: {e}")
        import traceback
        traceback.print_exc()
        bot_instance = None
        return None

@app.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    """Enhanced webhook processing with comprehensive error recovery"""

    try:
        body = await request.body()
        update_data = body.decode('utf-8')

        print(f"📥 Received webhook data: {len(update_data)} characters")

        # Parse JSON
        try:
            update_dict = json.loads(update_data)
            print(f"📋 Parsed update keys: {list(update_dict.keys())}")
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing error: {e}")
            return {"status": "error", "message": "Invalid JSON"}

        # Get bot instance FIRST before creating Update object
        try:
            bot = await get_bot_instance()
        except Exception as e:
            print(f"❌ Bot instance retrieval error: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": "Bot initialization failed"}

        if bot is None:
            print("❌ CRITICAL: Bot instance is None")
            return {"status": "error", "message": "Bot unavailable"}

        if not hasattr(bot, 'application') or bot.application is None:
            print("❌ CRITICAL: Bot application is None")
            return {"status": "error", "message": "Bot application unavailable"}

        # CRITICAL FIX: Create Update object using the SAME bot instance that will process it
        try:
            # Use the bot from our bot instance instead of the global telegram_bot
            if hasattr(bot.application, 'bot') and bot.application.bot:
                update = Update.de_json(update_dict, bot.application.bot)
                print(f"✅ Update object created successfully with correct bot instance")
            else:
                print("❌ Bot not available in application for Update creation")
                return {"status": "error", "message": "Bot not available"}
        except Exception as e:
            print(f"❌ Update object creation error: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": "Update parsing failed"}

        # Process the update
        try:
            await bot.application.process_update(update)
            print("✅ Update processed successfully")
            return {"status": "ok", "processed": True}
        except Exception as e:
            print(f"❌ Update processing error: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": "Processing failed"}

    except Exception as e:
        print(f"❌ Webhook error: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": "Request processing failed"}

async def process_update_async(application, update):
    """Process update asynchronously"""
    try:
        # Process the update through the application
        await application.process_update(update)
        print("✅ Update processed successfully")
    except Exception as e:
        print(f"❌ Error processing update: {str(e)}")
        import traceback
        traceback.print_exc()

@app.get("/webhook/telegram")
async def telegram_webhook_get():
    """Telegram webhook verification endpoint (GET requests)"""
    return {"status": "telegram webhook endpoint active", "service": "telegram-calendar-bot"}

# Payment Testing Endpoints
@app.post("/test/payment-success/{user_id}")
async def test_payment_success(user_id: str, plan_type: str = "monthly"):
    """Test payment success scenario"""
    try:
        print(f"🧪 Testing payment success for user: {user_id}")

        # Simulate payment success webhook data
        test_payment_data = {
            "id": f"test_payment_{user_id}",
            "customer_id": f"test_customer_{user_id}",
            "subscription_id": f"test_subscription_{user_id}",
            "amount": 1000 if plan_type == "monthly" else 10000,
            "currency": "USD",
            "metadata": {
                "user_identifier": user_id,
                "plan_type": plan_type,
                "platform": "telegram",
                "telegram_id": user_id
            }
        }

        # Process the simulated webhook
        payment_handler_instance = get_payment_handler()
        result = await payment_handler_instance.process_webhook({
            "type": "order.paid",
            "data": test_payment_data
        })

        return {
            "success": result["success"],
            "message": result.get("message", "Test completed"),
            "user_id": user_id,
            "plan_type": plan_type
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "user_id": user_id
        }

@app.post("/test/create-payment-link/{user_id}")
async def test_create_payment_link(user_id: str, plan_type: str = "monthly"):
    """Test payment link creation"""
    try:
        print(f"🧪 Testing payment link creation for user: {user_id}")

        # Create payment link
        payment_handler_instance = get_payment_handler()
        result = payment_handler_instance.create_payment_link(user_id, plan_type, "telegram")

        return {
            "success": result["success"],
            "payment_link": result.get("payment_link"),
            "amount": result.get("amount"),
            "plan_type": result.get("plan_type"),
            "user_id": user_id
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "user_id": user_id
        }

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
    print("🚀 Starting Telegram Calendar Bot Server...")

    # Validate required environment variables for Telegram
    required_vars = [
        "TELEGRAM_BOT_TOKEN",
        "ENCRYPTION_KEY",
        "GOOGLE_GEMINI_API_KEY",
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET"
    ]

    # Check Firebase configuration - detailed logging
    firebase_credentials_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "")
    firebase_project_id = os.getenv("FIREBASE_PROJECT_ID", "")
    firebase_private_key = os.getenv("FIREBASE_PRIVATE_KEY", "")

    print(f"🔍 Firebase Configuration Check:")
    print(f"   FIREBASE_CREDENTIALS_PATH: {'✅ Set' if firebase_credentials_path else '❌ Not set'}")
    print(f"   FIREBASE_PROJECT_ID: {'✅ Set' if firebase_project_id else '❌ Not set'}")
    print(f"   FIREBASE_PRIVATE_KEY: {'✅ Set' if firebase_private_key else '❌ Not set'}")

    # Check if Firebase credentials file exists
    if firebase_credentials_path:
        file_exists = os.path.exists(firebase_credentials_path)
        print(f"   Firebase credentials file exists: {'✅ Yes' if file_exists else '❌ No'} ({firebase_credentials_path})")
    else:
        print("   Firebase credentials file path not provided")

    # Check Firebase configuration status - simplified for Cloud Run
    firebase_configured = (
        (firebase_credentials_path) or  # Trust that the file exists in container
        (firebase_project_id and firebase_private_key)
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
        print("🚀 Telegram Calendar Bot Server is ready!")

    # Start the usage reset scheduler
    try:
        usage_scheduler_instance = get_usage_scheduler()
        usage_scheduler_instance.start()
        print("✅ Usage reset scheduler started")
    except Exception as e:
        print(f"⚠️  Failed to start usage scheduler: {e}")

    print("📱 Telegram Calendar Bot Server is ready!")

@app.on_event("shutdown")
async def shutdown_event():
    """Run shutdown tasks"""
    print("🛑 Shutting down Telegram Calendar Bot Server...")

if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")

    print("🎯 Telegram-Only Calendar Bot Server")
    print("   No WhatsApp dependencies")
    print("   Clean, focused implementation")
    print()

    # Run the application
    uvicorn.run(
        "telegram_server:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "False").lower() == "true",
        log_level="info"
    )
