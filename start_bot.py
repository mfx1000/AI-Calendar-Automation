#!/usr/bin/env python3
"""
Simple Telegram Calendar Bot Runner

Just run: python start_bot.py
"""

import os
import asyncio
import logging
import signal
import sys
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Import bot components AFTER loading environment variables
from telegram_bot import TelegramCalendarBot

class SimpleBotRunner:
    """Simple bot runner following telegram_main.py pattern"""

    def __init__(self):
        self.running = False

    def setup_signal_handlers(self):
        """Setup graceful shutdown handlers"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            self.running = False
            # Don't try to stop the bot here as it might cause event loop issues
            import sys
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def validate_environment(self) -> bool:
        """Validate required environment variables"""
        required_vars = ["TELEGRAM_BOT_TOKEN", "ENCRYPTION_KEY"]
        missing_vars = [var for var in required_vars if not os.getenv(var)]

        if missing_vars:
            print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
            return False

        print("✅ Environment validation passed")
        return True

    def run_polling(self):
        """Run bot with polling (synchronous approach)"""
        print("📡 Starting Telegram bot with polling...")
        self.running = True

        try:
            # Create bot instance
            bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
            if not bot_token:
                print("❌ Error: TELEGRAM_BOT_TOKEN not found")
                return

            telegram_bot = TelegramCalendarBot()

            # Check Google Calendar integration
            try:
                from google_calendar import calendar_manager
                print("✅ Google Calendar integration enabled")
            except Exception as e:
                print(f"⚠️  Google Calendar integration not available: {e}")

            # Run synchronously (this is what telegram_main.py does)
            telegram_bot.run_polling()

        except Exception as e:
            print(f"❌ Polling failed: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.running = False

    def run(self):
        """Main run method following telegram_main.py pattern"""
        print("🚀 Starting Telegram Calendar Bot...")
        print("📡 Running in polling mode...")
        print("   Press Ctrl+C to stop the bot")
        print()

        # Setup signal handlers
        self.setup_signal_handlers()

        # Create or get event loop FIRST
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Validate environment
        if not self.validate_environment():
            print("❌ Environment validation failed. Exiting...")
            return

        # Run polling synchronously (like telegram_main.py)
        self.run_polling()

        print("👋 Telegram Calendar Bot stopped")

def main():
    """Main entry point"""
    runner = SimpleBotRunner()
    runner.run()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("👋 Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)
