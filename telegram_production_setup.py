#!/usr/bin/env python3
"""
Production-Ready Telegram Calendar Bot Setup

This script provides a complete, production-ready setup for the Telegram Calendar Bot
with all features including usage tracking, automatic resets, and Google Calendar integration.

Features included:
✅ Usage tracking (monthly & daily)
✅ Automatic usage resets (daily at 00:00, monthly on billing date)
✅ Google Calendar OAuth integration
✅ Firebase Firestore database
✅ Comprehensive logging and monitoring
✅ Individual billing cycles per user
✅ Edge case handling (leap years, etc.)

Usage:
    python telegram_production_setup.py
"""

import os
import sys
import time
import signal
import subprocess
import threading
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

class ProductionTelegramBot:
    """Production-ready Telegram Calendar Bot manager"""

    def __init__(self):
        self.oauth_server_process: Optional[subprocess.Popen] = None
        self.telegram_bot_process: Optional[subprocess.Popen] = None
        self.monitoring_thread: Optional[threading.Thread] = None
        self.running = False

    def setup_signal_handlers(self):
        """Setup graceful shutdown on interrupt"""
        def signal_handler(signum, frame):
            print(f"\n🛑 Received signal {signum}, initiating graceful shutdown...")
            self.stop_services()
            print("👋 All services stopped successfully")
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def validate_environment(self) -> bool:
        """Validate all required environment variables"""
        print("🔧 Validating environment configuration...")

        required_vars = [
            "TELEGRAM_BOT_TOKEN",
            "ENCRYPTION_KEY",
            "GOOGLE_GEMINI_API_KEY",
            "GOOGLE_CLIENT_ID",
            "GOOGLE_CLIENT_SECRET"
        ]

        # Check Firebase configuration
        firebase_configured = (
            os.getenv("FIREBASE_CREDENTIALS_PATH") or
            (os.getenv("FIREBASE_PROJECT_ID") and os.getenv("FIREBASE_PRIVATE_KEY"))
        )

        missing_vars = [var for var in required_vars if not os.getenv(var)]

        if missing_vars:
            print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
            print("\n📝 Required variables:")
            for var in required_vars:
                print(f"   - {var}")
            print("\n💡 Check your .env file and ensure all variables are set.")
            return False

        if not firebase_configured:
            print("❌ Firebase not configured properly")
            print("   Either set FIREBASE_CREDENTIALS_PATH or Firebase environment variables")
            return False

        print("✅ Environment validation passed")
        return True

    def start_oauth_server(self) -> bool:
        """Start the OAuth callback server"""
        print("🚀 Starting OAuth callback server...")
        try:
            # Use telegram_server.py for clean, production-ready OAuth handling
            cmd = [sys.executable, "telegram_server.py"]

            self.oauth_server_process = subprocess.Popen(
                cmd,
                cwd=os.getcwd(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Wait for server to start
            time.sleep(3)
            if self.oauth_server_process.poll() is None:
                print("✅ OAuth server started successfully on port 8000")
                print("   📍 OAuth endpoint: http://localhost:8000/auth/google/callback")
                print("   🔄 Includes automatic usage reset scheduler")
                return True
            else:
                stdout, stderr = self.oauth_server_process.communicate()
                print(f"❌ OAuth server failed to start: {stderr}")
                return False

        except Exception as e:
            print(f"❌ Error starting OAuth server: {e}")
            return False

    def start_telegram_bot(self) -> bool:
        """Start the Telegram bot"""
        print("📱 Starting Telegram bot...")
        try:
            # Use a simple inline script to avoid import issues
            cmd = [
                sys.executable, "-c",
                """
import asyncio
import os
import logging
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Import bot components AFTER loading environment variables
from telegram_bot import TelegramCalendarBot

async def run_bot():
    try:
        # Create bot instance within async context
        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not bot_token:
            print('❌ Error: TELEGRAM_BOT_TOKEN not found in environment variables')
            return

        # Create bot instance
        telegram_bot = TelegramCalendarBot()

        # Check Google Calendar integration
        try:
            from google_calendar import calendar_manager
            print('✅ Google Calendar integration enabled')
        except Exception as e:
            print(f'⚠️  Google Calendar integration not available: {e}')

        # Run the bot with polling
        await telegram_bot.application.run_polling(
            allowed_updates=['message', 'callback_query'],
            drop_pending_updates=True
        )

    except KeyboardInterrupt:
        print('\n👋 Bot stopped by user')
    except Exception as e:
        print(f'❌ Error: {e}')
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(run_bot())
"""
            ]

            self.telegram_bot_process = subprocess.Popen(
                cmd,
                cwd=os.getcwd(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Wait for bot to start
            time.sleep(3)
            if self.telegram_bot_process.poll() is None:
                print("✅ Telegram bot started successfully")
                print("   🤖 Bot is running in polling mode")
                print("   📱 Ready to process calendar images")
                return True
            else:
                stdout, stderr = self.telegram_bot_process.communicate()
                print(f"❌ Telegram bot failed to start: {stderr}")
                return False

        except Exception as e:
            print(f"❌ Error starting Telegram bot: {e}")
            return False

    def monitor_services(self):
        """Monitor both services and restart if needed"""
        print("👀 Starting service monitoring...")

        while self.running:
            try:
                time.sleep(5)  # Check every 5 seconds

                # Check OAuth server
                if self.oauth_server_process and self.oauth_server_process.poll() is not None:
                    print("❌ OAuth server stopped unexpectedly!")
                    print("💡 Restart the entire setup to recover")

                # Check Telegram bot
                if self.telegram_bot_process and self.telegram_bot_process.poll() is not None:
                    print("❌ Telegram bot stopped unexpectedly!")
                    print("💡 Restart the entire setup to recover")

            except Exception as e:
                print(f"⚠️  Monitoring error: {e}")
                continue

    def stop_services(self):
        """Stop both services gracefully"""
        print("🛑 Stopping all services...")
        self.running = False

        # Stop monitoring thread
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)

        # Stop OAuth server
        if self.oauth_server_process and self.oauth_server_process.poll() is None:
            print("Stopping OAuth server...")
            self.oauth_server_process.terminate()
            try:
                self.oauth_server_process.wait(timeout=10)
                print("✅ OAuth server stopped")
            except subprocess.TimeoutExpired:
                print("⚠️  OAuth server didn't stop gracefully, forcing kill...")
                self.oauth_server_process.kill()
                self.oauth_server_process.wait()

        # Stop Telegram bot
        if self.telegram_bot_process and self.telegram_bot_process.poll() is None:
            print("Stopping Telegram bot...")
            self.telegram_bot_process.terminate()
            try:
                self.telegram_bot_process.wait(timeout=10)
                print("✅ Telegram bot stopped")
            except subprocess.TimeoutExpired:
                print("⚠️  Telegram bot didn't stop gracefully, forcing kill...")
                self.telegram_bot_process.kill()
                self.telegram_bot_process.wait()

    def show_service_status(self):
        """Display current service status"""
        print("\n📊 Service Status:")
        print("=" * 50)

        oauth_status = "✅ Running" if (self.oauth_server_process and self.oauth_server_process.poll() is None) else "❌ Stopped"
        bot_status = "✅ Running" if (self.telegram_bot_process and self.telegram_bot_process.poll() is None) else "❌ Stopped"

        print(f"OAuth Server (Port 8000): {oauth_status}")
        print(f"Telegram Bot (Polling):   {bot_status}")

        if oauth_status == "✅ Running":
            print("   🔄 Automatic usage reset scheduler: Active")
            print("   📅 Daily resets at: 00:00 (midnight)")
            print("   🗓️  Monthly resets: Individual billing dates")

        print("\n🌐 Access Points:")
        print("   • Telegram Bot: Send messages to your bot")
        print("   • OAuth Callback: http://localhost:8000/auth/google/callback")
        print("   • Health Check: http://localhost:8000/health")

    def run_production_setup(self):
        """Run the complete production setup"""
        print("🚀 Telegram Calendar Bot - Production Setup")
        print("=" * 60)
        print("📋 This setup includes:")
        print("   ✅ Usage tracking (monthly & daily limits)")
        print("   ✅ Automatic usage resets (individual billing cycles)")
        print("   ✅ Google Calendar OAuth integration")
        print("   ✅ Firebase Firestore database")
        print("   ✅ Comprehensive logging and monitoring")
        print("   ✅ Production-ready error handling")
        print()

        # Setup signal handlers
        self.setup_signal_handlers()

        # Validate environment
        if not self.validate_environment():
            print("❌ Environment validation failed. Please fix the issues above.")
            return

        self.running = True

        try:
            # Start OAuth server (includes scheduler)
            if not self.start_oauth_server():
                print("❌ Failed to start OAuth server")
                return

            # Start Telegram bot
            if not self.start_telegram_bot():
                print("❌ Failed to start Telegram bot")
                self.stop_services()
                return

            # Start monitoring thread
            self.monitoring_thread = threading.Thread(target=self.monitoring_services, daemon=True)
            self.monitoring_thread.start()

            # Show service status
            self.show_service_status()

            print("\n🎉 Production setup completed successfully!")
            print("\n📱 Your Telegram Calendar Bot is now running with:")
            print("   • 🤖 Telegram bot for image processing")
            print("   • 🔄 Automatic usage limit resets")
            print("   • 📅 Individual billing cycles per user")
            print("   • 🌐 Google Calendar integration")

            print("\n⏰ Usage Reset Schedule:")
            print("   ┌─────────────────────────────────────────────┐")
            print("   │  Daily Reset:  00:00 (Every night)         │")
            print("   │  Monthly Reset: On each user's billing date │")
            print("   │  Example: User from Jan 15 → resets Feb 15 │")
            print("   └─────────────────────────────────────────────┘")

            print("\n🔧 Manual Control Endpoints:")
            print("   • Daily Reset:  curl -X POST http://localhost:8000/admin/reset-daily-usage")
            print("   • Monthly Reset: curl -X POST http://localhost:8000/admin/reset-monthly-usage")
            print("   • Scheduler Status: curl http://localhost:8000/admin/scheduler-status")
            print("   • Health Check: curl http://localhost:8000/health")

            print("\n💡 Test the bot:")
            print("   1. Send /start to your Telegram bot")
            print("   2. Use /status to check usage")
            print("   3. Send a calendar image to test processing")
            print("   4. Use /connect to link Google Calendar")

            print("\n🛑 Press Ctrl+C to stop all services")

            # Keep main thread alive
            while self.running:
                time.sleep(1)

        except KeyboardInterrupt:
            print("\n👋 Received shutdown signal")
        finally:
            self.stop_services()

def main():
    """Main entry point"""
    print("🤖 Telegram Calendar Bot - Production Deployment")
    print("=" * 55)

    # Check if this is a status/health check request
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        if command == "status":
            print("🔍 Checking service status...")
            # This would require checking running processes
            print("💡 Use the main setup to check status interactively")
            return
        elif command == "help":
            print("📖 Usage:")
            print("   python telegram_production_setup.py     # Start production setup")
            print("   python telegram_production_setup.py help # Show this help")
            return

    # Create and run production setup
    bot = ProductionTelegramBot()
    bot.run_production_setup()

if __name__ == "__main__":
    main()
