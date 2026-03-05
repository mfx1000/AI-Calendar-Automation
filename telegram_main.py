#!/usr/bin/env python3
"""
Standalone Telegram Calendar Bot Runner

This script runs the Telegram Calendar Bot independently without any WhatsApp dependencies.
It provides a clean, standalone implementation for Telegram-only deployments.

Features:
- Independent Telegram bot operation
- No WhatsApp dependencies or imports
- Polling and webhook support
- Health checks and monitoring
- Graceful error handling
"""

import os
import asyncio
import logging
import signal
import sys
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, RedirectResponse
import uvicorn
from urllib.parse import urlparse, parse_qs

# Load environment variables FIRST
load_dotenv()

# Import Telegram bot components AFTER loading env vars
from database import db
from scheduler import usage_scheduler

# Import telegram_bot after environment is loaded
try:
    from telegram_bot import telegram_bot
except ValueError as e:
    if "TELEGRAM_BOT_TOKEN" in str(e):
        telegram_bot = None
        logging.warning("TELEGRAM_BOT_TOKEN not found - will be validated later")
    else:
        raise

# Import Google Calendar manager for OAuth handling
from google_calendar import calendar_manager

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramBotRunner:
    """Standalone Telegram bot runner"""

    def __init__(self):
        self.running = False
        self.mode = "polling"  # Default to polling
        self.app = None  # FastAPI app for OAuth callbacks

    def create_oauth_app(self):
        """Create FastAPI app for OAuth callbacks"""
        self.app = FastAPI(title="Telegram Calendar Bot OAuth", version="1.0.0")

        @self.app.get("/auth/google/callback")
        async def google_oauth_callback(
            code: str = Query(..., description="Authorization code from Google"),
            state: str = Query(..., description="State parameter with user ID"),
            scope: Optional[str] = Query(None, description="Granted scopes"),
            error: Optional[str] = Query(None, description="Error from Google")
        ):
            """Handle Google OAuth callback"""
            try:
                logger.info(f"🔑 Received OAuth callback for user: {state}")

                if error:
                    logger.error(f"OAuth error: {error}")
                    return HTMLResponse(f"""
                    <!DOCTYPE html>
                    <html>
                    <head><title>OAuth Error</title></head>
                    <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                        <h1 style="color: #dc3545;">❌ OAuth Error</h1>
                        <p>Error: {error}</p>
                        <p>Please try connecting your calendar again from Telegram.</p>
                    </body>
                    </html>
                    """)

                if not code or not state:
                    logger.error("Missing code or state parameter")
                    return HTMLResponse("""
                    <!DOCTYPE html>
                    <html>
                    <head><title>OAuth Error</title></head>
                    <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                        <h1 style="color: #dc3545;">❌ OAuth Error</h1>
                        <p>Missing authorization parameters.</p>
                        <p>Please try connecting your calendar again from Telegram.</p>
                    </body>
                    </html>
                    """)

                # Exchange code for tokens
                logger.info("🔄 Exchanging authorization code for tokens...")
                success = await calendar_manager.handle_oauth_callback(code, state)

                if success:
                    logger.info(f"✅ OAuth successful for user: {state}")

                    # Extract Telegram user ID from state (format: tg_123456789)
                    telegram_user_id = state.replace("tg_", "")

                    # TODO: Send success message to Telegram user
                    # This would require having the Telegram bot instance available here

                    return HTMLResponse(f"""
                    <!DOCTYPE html>
                    <html>
                    <head><title>Calendar Connected!</title></head>
                    <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                        <h1 style="color: #28a745;">✅ Calendar Connected Successfully!</h1>
                        <p>Your Google Calendar has been connected to the Telegram Calendar Bot.</p>
                        <p><strong>What you can do now:</strong></p>
                        <ul style="text-align: left; display: inline-block;">
                            <li>📷 Send calendar images to extract events</li>
                            <li>📅 Events will be automatically added to your Google Calendar</li>
                            <li>📊 Check your usage with /status command</li>
                        </ul>
                        <p style="margin-top: 30px;">
                            <strong>Next Steps:</strong><br>
                            Return to Telegram and send a calendar image to get started!
                        </p>
                    </body>
                    </html>
                    """)
                else:
                    logger.error(f"OAuth failed for user: {state}")
                    return HTMLResponse("""
                    <!DOCTYPE html>
                    <html>
                    <head><title>OAuth Failed</title></head>
                    <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                        <h1 style="color: #dc3545;">❌ Connection Failed</h1>
                        <p>Failed to connect your Google Calendar.</p>
                        <p>Please try again from Telegram by using the /connect command.</p>
                    </body>
                    </html>
                    """)

            except Exception as e:
                logger.error(f"OAuth callback error: {e}")
                return HTMLResponse(f"""
                <!DOCTYPE html>
                <html>
                <head><title>OAuth Error</title></head>
                <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                    <h1 style="color: #dc3545;">❌ OAuth Error</h1>
                    <p>An unexpected error occurred: {str(e)}</p>
                    <p>Please try connecting your calendar again from Telegram.</p>
                </body>
                </html>
                """)

        @self.app.get("/")
        async def root():
            """Root endpoint"""
            return {
                "message": "Telegram Calendar Bot OAuth Service",
                "status": "running",
                "version": "1.0.0"
            }

        @self.app.get("/health")
        async def health():
            """Health check endpoint"""
            return {"status": "healthy", "service": "oauth_callback"}

        return self.app

    # def setup_signal_handlers(self):
    #     """Setup graceful shutdown handlers"""
    #     def signal_handler(signum, frame):
    #         logger.info(f"Received signal {signum}, shutting down gracefully...")
    #         self.running = False
    #         telegram_bot.application.stop()

    #     signal.signal(signal.SIGINT, signal_handler)
    #     signal.signal(signal.SIGTERM, signal_handler)

    # def setup_signal_handlers(self):
    #     """Setup graceful shutdown handlers"""
    #     def signal_handler(signum, frame):
    #         logger.info(f"Received signal {signum}, shutting down gracefully...")
    #         self.running = False
            
    #         # Schedule the coroutine to be executed in the event loop
    #         try:
    #             loop = asyncio.get_running_loop()
    #             # Use create_task to schedule the coroutine
    #             loop.create_task(telegram_bot.application.stop())
    #         except RuntimeError:
    #             # Fallback if no running loop
    #             logger.warning("No running event loop, forcing exit...")
    #             import sys
    #             sys.exit(0)

    #     signal.signal(signal.SIGINT, signal_handler)
    #     signal.signal(signal.SIGTERM, signal_handler)


    async def validate_environment(self) -> bool:
        """Validate required environment variables"""
        logger.info("🔧 Validating environment configuration...")

        required_vars = [
            "TELEGRAM_BOT_TOKEN",
            "ENCRYPTION_KEY",
            "GOOGLE_GEMINI_API_KEY"
        ]

        # Check Firebase configuration (either service account or environment variables)
        firebase_configured = (
            os.getenv("FIREBASE_CREDENTIALS_PATH") or
            (os.getenv("FIREBASE_PROJECT_ID") and os.getenv("FIREBASE_PRIVATE_KEY"))
        )

        missing_vars = [var for var in required_vars if not os.getenv(var)]

        if missing_vars:
            logger.error(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
            return False

        if not firebase_configured:
            logger.error("❌ Firebase not configured - set FIREBASE_CREDENTIALS_PATH or Firebase environment variables")
            return False

        # Optional variables (warnings only)
        optional_warnings = []
        if not os.getenv("GOOGLE_CLIENT_ID") or not os.getenv("GOOGLE_CLIENT_SECRET"):
            optional_warnings.append("Google Calendar integration may not work without OAuth credentials")

        if optional_warnings:
            for warning in optional_warnings:
                logger.warning(f"⚠️  {warning}")

        logger.info("✅ Environment validation passed")
        return True

    async def initialize_components(self) -> bool:
        """Initialize all bot components"""
        logger.info("🚀 Initializing Telegram Calendar Bot components...")

        try:
            # Test Firebase connection
            logger.info("🔗 Testing Firebase connection...")
            test_user = await db.create_user("test_user", "telegram")
            if test_user:
                logger.info("✅ Firebase connection successful")
            else:
                logger.error("❌ Firebase connection failed")
                return False

            # Start usage scheduler
            # logger.info("📅 Starting usage reset scheduler...")
            # usage_scheduler.start()
            # if usage_scheduler.is_running:
            #     logger.info("✅ Usage scheduler started successfully")
            # else:
            #     logger.warning("⚠️  Usage scheduler failed to start")

            logger.info("✅ All components initialized successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Component initialization failed: {e}")
            return False

    # async def run_polling(self):
    #     """Run bot with polling (development mode)"""
    #     logger.info("📡 Starting Telegram bot with polling...")
    #     self.running = True

    #     try:
    #         await telegram_bot.application.run_polling(
    #             allowed_updates=["message", "callback_query"],
    #             drop_pending_updates=True,
    #             close_loop=False
    #         )
    #     except Exception as e:
    #         logger.error(f"❌ Polling failed: {e}")
    #     finally:
    #         self.running = False

    def run_polling(self):
        """Run bot with polling (development mode)"""
        logger.info("📡 Starting Telegram bot with polling...")
        self.running = True

        try:
            telegram_bot.application.run_polling(  # Remove await
                allowed_updates=["message", "callback_query"],
                drop_pending_updates=True
            )
        except Exception as e:
            logger.error(f"❌ Polling failed: {e}")
        finally:
            self.running = False



    # async def run_webhook(self, webhook_url: str, port: int = 8080):
    #     """Run bot with webhook (production mode)"""
    #     logger.info(f"🌐 Starting Telegram bot with webhook on port {port}")
    #     self.running = True

    #     try:
    #         await telegram_bot.application.run_webhook(
    #             listen="0.0.0.0",
    #             port=port,
    #             url_path=f"/webhook/telegram/{telegram_bot.bot_token.split(':')[0]}",
    #             webhook_url=webhook_url,
    #             allowed_updates=["message", "callback_query"],
    #             drop_pending_updates=True,
    #             close_loop=False
    #         )
    #     except Exception as e:
    #         logger.error(f"❌ Webhook failed: {e}")
    #     finally:
    #         self.running = False


    def run_webhook(self, webhook_url: str, port: int = 8080):  # Remove async
        """Run bot with webhook (production mode)"""
        logger.info(f"🌐 Starting Telegram bot with webhook on port {port}")
        self.running = True

        try:
            telegram_bot.application.run_webhook(  # Remove await
                listen="0.0.0.0",
                port=port,
                url_path=f"/webhook/telegram/{telegram_bot.bot_token.split(':')[0]}",
                webhook_url=webhook_url,
                allowed_updates=["message", "callback_query"],
                drop_pending_updates=True
            )
        except Exception as e:
            logger.error(f"❌ Webhook failed: {e}")
        finally:
            self.running = False


    async def run_health_check(self) -> dict:
        """Run health check"""
        try:
            health_status = {
                "status": "healthy",
                "telegram_bot": "unknown",
                "database": "unknown",
                "scheduler": "unknown",
                "mode": self.mode
            }

            # Check Firebase connectivity
            try:
                test_user = await db.create_user("health_check", "telegram")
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
            if not usage_scheduler.is_running:
                health_status["status"] = "unhealthy"

            # Check telegram bot
            if hasattr(telegram_bot, 'bot_token') and telegram_bot.bot_token:
                health_status["telegram_bot"] = "configured"
            else:
                health_status["telegram_bot"] = "error"
                health_status["status"] = "unhealthy"

            return health_status

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    # async def run(self):
    #     """Main run method"""
    #     logger.info("🎯 Starting Telegram Calendar Bot (Standalone Mode)")

    #     # Setup signal handlers
    #     self.setup_signal_handlers()

    #     # Validate environment
    #     if not await self.validate_environment():
    #         logger.error("❌ Environment validation failed. Exiting...")
    #         return

    #     # Initialize components
    #     if not await self.initialize_components():
    #         logger.error("❌ Component initialization failed. Exiting...")
    #         return

    #     # Determine run mode
    #     webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL")
    #     webhook_port = int(os.getenv("TELEGRAM_WEBHOOK_PORT", "8080"))

    #     if webhook_url:
    #         self.mode = "webhook"
    #         logger.info(f"🌐 Running in webhook mode: {webhook_url}")
    #         await self.run_webhook(webhook_url, webhook_port)
    #     else:
    #         self.mode = "polling"
    #         logger.info("📡 Running in polling mode")
    #         await self.run_polling()

    #     logger.info("👋 Telegram Calendar Bot stopped")

    # async def run(self):
    #     """Main run method"""
    #     logger.info("🎯 Starting Telegram Calendar Bot (Standalone Mode)")

    #     # Setup signal handlers
    #     self.setup_signal_handlers()

    #     # Validate environment
    #     if not await self.validate_environment():
    #         logger.error("❌ Environment validation failed. Exiting...")
    #         return

    #     # Initialize components
    #     if not await self.initialize_components():
    #         logger.error("❌ Component initialization failed. Exiting...")
    #         return

    #     # Determine run mode
    #     webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL")
    #     webhook_port = int(os.getenv("TELEGRAM_WEBHOOK_PORT", "8080"))

    #     if webhook_url:
    #         self.mode = "webhook"
    #         logger.info(f"🌐 Running in webhook mode: {webhook_url}")
    #         self.run_webhook(webhook_url, webhook_port)  # Remove await
    #     else:
    #         self.mode = "polling"
    #         logger.info("📡 Running in polling mode")
    #         self.run_polling()  # Remove await

    #     logger.info("👋 Telegram Calendar Bot stopped")

    def run(self):  # Remove async
        """Main run method"""
        logger.info("🎯 Starting Telegram Calendar Bot (Standalone Mode)")

        # Setup signal handlers
        #Removing this function to handle Interrupt Ctrl+C type to stop the program
        # self.setup_signal_handlers()  

        # Create or get event loop FIRST
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Validate environment (make this sync or use asyncio.run)
        # import asyncio
        # if not asyncio.run(self.validate_environment()):
        #     logger.error("❌ Environment validation failed. Exiting...")
        #     return

        # # Initialize components (make this sync or use asyncio.run)
        # if not asyncio.run(self.initialize_components()):
        #     logger.error("❌ Component initialization failed. Exiting...")
        #     return

        # Run async initialization in the event loop
        if not loop.run_until_complete(self.validate_environment()):
            logger.error("❌ Environment validation failed. Exiting...")
            return

        if not loop.run_until_complete(self.initialize_components()):
            logger.error("❌ Component initialization failed. Exiting...")
            return

        # Determine run mode
        webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL")
        webhook_port = int(os.getenv("TELEGRAM_WEBHOOK_PORT", "8080"))

        if webhook_url:
            self.mode = "webhook"
            logger.info(f"🌐 Running in webhook mode: {webhook_url}")
            self.run_webhook(webhook_url, webhook_port)  # Already synchronous
        else:
            self.mode = "polling"
            logger.info("📡 Running in polling mode")
            self.run_polling()  # Already synchronous

        logger.info("👋 Telegram Calendar Bot stopped")



# async def main():
#     """Main entry point"""
#     runner = TelegramBotRunner()

#     # Handle command line arguments
#     if len(sys.argv) > 1:
#         command = sys.argv[1].lower()

#         if command == "health":
#             health = await runner.run_health_check()
#             print(f"Health Status: {health.get('status', 'unknown')}")
#             for key, value in health.items():
#                 if key != "status":
#                     print(f"  {key}: {value}")
#             return
#         elif command == "validate":
#             success = await runner.validate_environment()
#             print(f"Environment validation: {'✅ PASSED' if success else '❌ FAILED'}")
#             return
#         else:
#             print("Usage: python telegram_main.py [health|validate]")
#             return

#     # Run the bot
#     await runner.run()

def main():  # Remove async
    """Main entry point"""
    runner = TelegramBotRunner()

    # Handle command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == "health":
            # Make health check sync or use asyncio.run() only here
            import asyncio
            health = asyncio.run(runner.run_health_check())
            print(f"Health Status: {health.get('status', 'unknown')}")
            for key, value in health.items():
                if key != "status":
                    print(f"  {key}: {value}")
            return
        elif command == "validate":
            # Make validation sync or use asyncio.run() only here  
            import asyncio
            success = asyncio.run(runner.validate_environment())
            print(f"Environment validation: {'✅ PASSED' if success else '❌ FAILED'}")
            return
        else:
            print("Usage: python telegram_main.py [health|validate]")
            return

    # Run the bot synchronously
    runner.run()  # Remove await

if __name__ == "__main__":
    try:
        main()  # Remove asyncio.run()
    except KeyboardInterrupt:
        logger.info("👋 Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)


# if __name__ == "__main__":
#     # Run with proper async handling
#     try:
#         asyncio.run(main())
#     except KeyboardInterrupt:
#         logger.info("👋 Received keyboard interrupt, shutting down...")
#     except Exception as e:
#         logger.error(f"❌ Fatal error: {e}")
#         sys.exit(1)
