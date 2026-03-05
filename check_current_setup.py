#!/usr/bin/env python3
"""
Check Current Calendar Setup and Debug Timezone Issues

This script helps diagnose why events are still appearing at wrong times.
"""

import os
import asyncio
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def check_current_setup():
    """Check the current calendar setup and diagnose issues"""
    print("🔍 CHECKING CURRENT CALENDAR SETUP")
    print("=" * 50)

    # Check environment variables
    print("📋 Environment Variables:")
    required_vars = [
        'GOOGLE_CLIENT_ID',
        'GOOGLE_CLIENT_SECRET',
        'GOOGLE_REDIRECT_URI',
        'TELEGRAM_BOT_TOKEN'
    ]

    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Show partial value for security
            if 'SECRET' in var or 'TOKEN' in var:
                print(f"   ✅ {var}: {value[:10]}...")
            else:
                print(f"   ✅ {var}: {value}")
        else:
            print(f"   ❌ {var}: Not set")
            missing_vars.append(var)

    print()

    # Check current time
    print("🕐 Current System Time:")
    now = datetime.now()
    print(f"   Local time: {now}")
    print(f"   UTC time: {datetime.utcnow()}")
    print(f"   Timezone info: {now.astimezone().tzinfo}")
    print()

    # Check if we can import the modules
    print("📦 Module Imports:")
    try:
        from database import db
        print("   ✅ Database module imported")

        # Try to initialize (this will fail if ENCRYPTION_KEY is missing)
        try:
            db_user = await db.get_user_by_telegram("test_user")
            print("   ✅ Database connection working")
        except Exception as e:
            print(f"   ⚠️  Database connection issue: {str(e)[:100]}...")

    except ImportError as e:
        print(f"   ❌ Database import failed: {e}")

    try:
        from google_calendar import calendar_manager
        print("   ✅ Google Calendar module imported")
    except Exception as e:
        print(f"   ❌ Google Calendar import failed: {e}")

    print()

    # Show troubleshooting steps
    print("🔧 TROUBLESHOOTING STEPS:")
    print("=" * 30)

    print("1. 🌍 Check Google Calendar Timezone:")
    print("   - Go to https://calendar.google.com")
    print("   - Click gear icon → Settings → General")
    print("   - Set timezone to: Asia/Kolkata (IST)")
    print("   - Save changes")

    print("\n2. 🔄 Re-authorize Calendar Connection:")
    print("   - Disconnect current calendar: /disconnect")
    print("   - Reconnect: /connect")
    print("   - Click the authorization link")
    print("   - Grant ALL requested permissions")
    print("   - Look for 'calendar.settings.readonly' permission")

    print("\n3. 📊 Check Logs When Adding Events:")
    print("   - Send a calendar image")
    print("   - Look for: '🌍 Detected user timezone: X'")
    print("   - If it shows UTC, timezone detection failed")

    print("\n4. 🐛 Debug Commands:")
    print("   - /status - Check current connection")
    print("   - /connect - Get new authorization link")
    print("   - /disconnect - Remove current connection")

    print("\n5. 📱 Telegram Bot Logs:")
    print("   - When you run the bot, check the console output")
    print("   - Look for timezone detection messages")
    print("   - Check for any error messages")

    print("\n" + "=" * 50)
    print("🎯 EXPECTED LOG OUTPUT:")
    print("When timezone detection works, you should see:")
    print("   🌍 Detected user timezone: Asia/Kolkata")
    print("   🌍 Adding events using timezone: Asia/Kolkata")
    print("")
    print("If you see UTC instead, the detection failed.")

    print("\n📞 If issues persist:")
    print("- Check that your Google Calendar timezone is set to IST")
    print("- Make sure you approved all permissions during OAuth")
    print("- Verify the logs show the correct timezone detection")

def main():
    """Main function"""
    print("🕵️ Calendar Setup Diagnostic Tool")
    print("This helps debug timezone and calendar connection issues")
    print()

    asyncio.run(check_current_setup())

if __name__ == "__main__":
    main()
