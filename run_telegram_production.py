#!/usr/bin/env python3
"""
Production Runner for Telegram Calendar Bot

This script runs the complete Telegram bot system for production:
- FastAPI server with webhook endpoints
- Telegram bot in webhook mode
- Background schedulers
- Health monitoring

Usage:
    python run_telegram_production.py

Environment Variables Required:
    TELEGRAM_BOT_TOKEN=your_bot_token
    WEBHOOK_URL=https://yourdomain.com/webhook/telegram
    PORT=8000 (optional, defaults to 8000)
"""

import os
import asyncio
import signal
import sys
from dotenv import load_dotenv
import uvicorn
from fastapi import FastAPI
import threading
import time

# Load environment variables
load_dotenv()

# Import our modules
from telegram_bot import TelegramCalendarBot
from telegram_server import app as fastapi_app
from database import db
from scheduler import usage_scheduler

class ProductionRunner:
    def __init__(self):
        self.telegram_bot = None
        self.webhook_url = os.getenv("WEBHOOK_URL")
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.port = int(os.getenv("PORT", "8000"))

        # Validate required environment variables
        self._validate_environment()

        print("🚀 Telegram Calendar Bot - Production Mode")
        print("=" * 60)
        print(f"   Webhook URL: {self.webhook_url}")
        print(f"   Port: {self.port}")
        print(f"   Bot Token: {self.bot_token[:10]}...{self.bot_token[-5:] if self.bot_token else 'None'}")
        print()

    def _validate_environment(self):
        """Validate required environment variables"""
        required_vars = [
            "TELEGRAM_BOT_TOKEN",
            "WEBHOOK_URL",
            "ENCRYPTION_KEY",
            "GOOGLE_GEMINI_API_KEY",
            "GOOGLE_CLIENT_ID",
            "GOOGLE_CLIENT_SECRET"
        ]

        missing_vars = [var for var in required_vars if not os.getenv(var)]
        if missing_vars:
            print("❌ Missing required environment variables:")
            for var in missing_vars:
                print(f"   - {var}")
            print("\nPlease check your .env file and ensure all variables are set.")
            sys.exit(1)

        # Validate webhook URL format
        if not self.webhook_url.startswith("https://"):
            print("❌ WEBHOOK_URL must use HTTPS for production")
            sys.exit(1)

        print("✅ Environment validation passed")

    async def setup_webhook(self):
        """Set up Telegram webhook"""
        try:
            print("🔧 Setting up Telegram webhook...")

            # Initialize bot
            self.telegram_bot = TelegramCalendarBot()

            # Set webhook using Telegram API
            import requests
            api_url = f"https://api.telegram.org/bot{self.bot_token}/setWebhook"
            params = {
                "url": self.webhook_url,
                "drop_pending_updates": True,
                "allowed_updates": ["message", "callback_query"]
            }

            response = requests.post(api_url, json=params, timeout=30)

            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    print("✅ Webhook setup successful!")
                    return True
                else:
                    print(f"❌ Webhook setup failed: {result.get('description', 'Unknown error')}")
                    return False
            else:
                print(f"❌ HTTP Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"❌ Webhook setup error: {str(e)}")
            return False

    def run_fastapi_server(self):
        """Run FastAPI server in a separate thread"""
        print(f"🌐 Starting FastAPI server on port {self.port}...")

        # Configure uvicorn
        config = uvicorn.Config(
            app=fastapi_app,
            host="0.0.0.0",
            port=self.port,
            log_level="info",
            access_log=True
        )

        server = uvicorn.Server(config)
        server.run()

    async def health_check_loop(self):
        """Periodic health check loop"""
        print("🔍 Starting health check loop...")

        while True:
            try:
                # Check webhook status
                import requests
                api_url = f"https://api.telegram.org/bot{self.bot_token}/getWebhookInfo"
                response = requests.get(api_url, timeout=10)

                if response.status_code == 200:
                    result = response.json()
                    if result.get("ok"):
                        webhook_info = result.get("result", {})
                        webhook_url = webhook_info.get("url", "")

                        if webhook_url == self.webhook_url:
                            print("✅ Webhook is active and correctly configured")
                        else:
                            print(f"⚠️  Webhook URL mismatch: expected {self.webhook_url}, got {webhook_url}")
                    else:
                        print("❌ Webhook health check failed")
                else:
                    print(f"❌ Webhook API error: {response.status_code}")

            except Exception as e:
                print(f"❌ Health check error: {str(e)}")

            # Wait 5 minutes before next check
            await asyncio.sleep(300)

    async def run_production(self):
        """Run the complete production system"""
        print("🎯 Starting production system...")

        try:
            # Setup webhook first
            webhook_success = await self.setup_webhook()
            if not webhook_success:
                print("❌ Failed to setup webhook. Exiting.")
                return

            # Start background tasks
            print("🔄 Starting background services...")

            # Start usage scheduler
            usage_scheduler.start()
            print("✅ Usage scheduler started")

            # Start health check loop
            asyncio.create_task(self.health_check_loop())

            # Start FastAPI server in a separate thread
            server_thread = threading.Thread(target=self.run_fastapi_server, daemon=True)
            server_thread.start()
            print("✅ FastAPI server started")

            print("\n🎉 Production system is running!")
            print("=" * 60)
            print("   📱 Telegram webhook: Active")
            print("   🌐 FastAPI server: Running")
            print("   🔄 Background tasks: Active")
            print("   🏥 Health monitoring: Active")
            print()
            print("💡 Your bot is now ready for production traffic!")
            print(f"   Webhook URL: {self.webhook_url}")
            print(f"   Health check: http://localhost:{self.port}/health")
            print()
            print("📋 To stop the system, press Ctrl+C")

            # Keep the main thread alive
            while True:
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            print("\n🛑 Shutdown signal received...")
            await self.shutdown()
        except Exception as e:
            print(f"\n❌ Production system error: {str(e)}")
            await self.shutdown()

    async def shutdown(self):
        """Clean shutdown of all services"""
        print("🔄 Shutting down services...")

        try:
            # Stop usage scheduler
            usage_scheduler.stop()
            print("✅ Usage scheduler stopped")

            # Remove webhook
            print("🔄 Removing webhook...")
            import requests
            api_url = f"https://api.telegram.org/bot{self.bot_token}/deleteWebhook"
            requests.post(api_url, json={"drop_pending_updates": True}, timeout=10)
            print("✅ Webhook removed")

        except Exception as e:
            print(f"⚠️  Error during shutdown: {str(e)}")

        print("👋 Production system shut down gracefully")
        sys.exit(0)

def main():
    """Main entry point"""
    # Check if we're in production mode
    if not os.getenv("WEBHOOK_URL"):
        print("❌ Production mode requires WEBHOOK_URL environment variable")
        print("   Example: WEBHOOK_URL=https://yourdomain.com/webhook/telegram")
        sys.exit(1)

    # Create production runner
    runner = ProductionRunner()

    # Handle shutdown signals
    def signal_handler(signum, frame):
        print(f"\n🛑 Received signal {signum}, initiating shutdown...")
        asyncio.create_task(runner.shutdown())

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Run production system
    asyncio.run(runner.run_production())

if __name__ == "__main__":
    main()
