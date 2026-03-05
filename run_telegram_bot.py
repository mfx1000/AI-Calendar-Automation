#!/usr/bin/env python3
"""
Simple runner script for Telegram Calendar Bot

This is the easiest way to start the Telegram bot.
Just run: python run_telegram_bot.py
"""

import sys
import os
from pathlib import Path

def main():
    """Run the Telegram bot"""
    print("🚀 Starting Telegram Calendar Bot...")

    # Change to the directory where this script is located
    script_dir = Path(__file__).parent
    os.chdir(script_dir)

    # Check if .env file exists
    if not Path('.env').exists():
        print("❌ .env file not found!")
        print("   Please create a .env file based on .env.example")
        print("   Make sure to set TELEGRAM_BOT_TOKEN and other required variables")
        sys.exit(1)

    # Check if Firebase credentials exist
    firebase_path = os.getenv('FIREBASE_CREDENTIALS_PATH')
    if firebase_path and not Path(firebase_path).exists():
        print(f"❌ Firebase credentials not found at: {firebase_path}")
        print("   Please check your FIREBASE_CREDENTIALS_PATH in .env")
        sys.exit(1)

    # Run the telegram bot
    try:
        print("📡 Running Telegram bot with polling...")
        print("   Press Ctrl+C to stop the bot")
        print()

        # Import and run the async main function properly
        import asyncio
        from telegram_main import main as telegram_main_func

        # Run the async main function with proper event loop handling
        asyncio.run(telegram_main_func())

    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
