#!/usr/bin/env python3
"""
Debug script to check timezone detection for Google Calendar

This script helps diagnose timezone detection issues.
"""

import os
import sys
from datetime import datetime

def debug_timezone_issue():
    """Debug the timezone detection issue"""
    print("🕵️ TIMEZONE DETECTION DEBUG")
    print("=" * 50)

    print("🔍 Checking current system settings...")

    # Check current system time
    now = datetime.now()
    print(f"🕐 Current system time: {now}")
    print(f"🕐 Current system UTC time: {datetime.utcnow()}")

    print("\n📋 What to check:")

    print("1. 🌍 User's Google Calendar timezone setting:")
    print("   - Go to Google Calendar → Settings → General → Time zone")
    print("   - Make sure it's set to your correct timezone (Asia/Kolkata for IST)")

    print("\n2. 🔑 OAuth Scopes:")
    print("   - The app needs 'calendar.settings.readonly' scope")
    print("   - You may need to re-authorize the app with new permissions")

    print("\n3. 🔄 Token Refresh:")
    print("   - Old tokens don't include new scopes")
    print("   - Reconnect your calendar to get new permissions")

    print("\n4. 🐛 Debug Steps:")
    print("   - Check the console logs when adding events")
    print("   - Look for: '🌍 Detected user timezone: X'")
    print("   - If it shows UTC, timezone detection failed")

    print("\n5. 🛠️ Manual Fix:")
    print("   - Disconnect and reconnect your calendar")
    print("   - Make sure to approve all requested permissions")

    print("\n" + "=" * 50)
    print("🎯 EXPECTED BEHAVIOR:")
    print("✅ Timezone detection should show: '🌍 Detected user timezone: Asia/Kolkata'")
    print("✅ 11:00 AM event should appear at 11:00 AM in your calendar")
    print("✅ No 5.5 hour time shift")

    print("\n🔧 If still having issues:")
    print("- Check your Google Calendar timezone settings")
    print("- Re-authorize the calendar connection")
    print("- Verify the detected timezone in the logs")

if __name__ == "__main__":
    debug_timezone_issue()
