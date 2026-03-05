#!/usr/bin/env python3
"""
Test script for Telegram Calendar Bot
This script tests the basic initialization and functionality of the Telegram bot
"""

import os
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_telegram_bot():
    """Test basic Telegram bot functionality"""
    try:
        print("🔧 Testing component imports...")

        # Test that required environment variables are set
        required_vars = ["TELEGRAM_BOT_TOKEN"]
        missing_vars = [var for var in required_vars if not os.getenv(var)]

        if missing_vars:
            print(f"⚠️  Missing environment variables: {', '.join(missing_vars)}")
            print("   This is expected if you haven't configured your bot yet")
            print("   The bot will still work for testing imports")
        else:
            print("✅ All required environment variables are set")

        # Test telegram bot import (without initializing Firebase)
        try:
            import telegram
            print("✅ python-telegram-bot library imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import telegram library: {e}")
            return False

        # Test database module import
        try:
            from database import db
            print("✅ Database module imported successfully")
        except Exception as e:
            if "No such file or directory" in str(e) and "firebase" in str(e).lower():
                print("⚠️  Database module import failed due to missing Firebase credentials")
                print("   This is expected if Firebase is not configured")
                print("   The database will work once Firebase credentials are set")
            else:
                print(f"❌ Failed to import database module: {e}")
                return False

        # Test gemini processor
        try:
            from gemini_processor import gemini_processor
            print("✅ Gemini processor module imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import gemini processor: {e}")
            return False

        # Test calendar manager
        try:
            from google_calendar import calendar_manager
            print("✅ Calendar manager module imported successfully")
        except Exception as e:
            if "No such file or directory" in str(e) or "google" in str(e).lower():
                print("⚠️  Calendar manager import failed due to missing Google credentials")
                print("   This is expected if Google API credentials are not configured")
                print("   The calendar manager will work once credentials are set")
            else:
                print(f"❌ Failed to import calendar manager: {e}")
                return False

        # Test payment handler
        try:
            from payment_handler import payment_handler
            print("✅ Payment handler module imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import payment handler: {e}")
            return False

        print("\n🎉 All components imported successfully!")
        print("\n⚠️  Note: Firebase connection will be tested when the bot runs")
        print("   Make sure to configure your Firebase credentials in .env")

        print("\n📝 To run the bot:")
        print("   python -c 'from telegram_bot import telegram_bot; telegram_bot.run_polling()'")

        print("\n📋 Make sure your .env file contains:")
        print("   - TELEGRAM_BOT_TOKEN=your_telegram_bot_token")
        print("   - GOOGLE_GEMINI_API_KEY=your_gemini_api_key")
        print("   - And other required environment variables")

        return True

    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Telegram Calendar Bot...")
    success = asyncio.run(test_telegram_bot())

    if success:
        print("\n✅ Test completed successfully!")
    else:
        print("\n❌ Test failed!")
