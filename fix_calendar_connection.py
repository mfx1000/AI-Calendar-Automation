#!/usr/bin/env python3
"""
Fix the calendar connection for the specific user

This script fixes the calendar_connected flag for the user who has tokens but shows as not connected.
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import database
from database import db

async def fix_calendar_connection(user_identifier: str):
    """Fix the calendar connection by setting calendar_connected to True"""
    print(f"🔧 Fixing calendar connection for user: {user_identifier}")
    print("=" * 60)

    try:
        # Clean the identifier for database lookup
        doc_id = user_identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
        print(f"   Looking up document with ID: {doc_id}")

        # Get the document directly
        from database import db as db_instance
        doc_ref = db_instance.db.collection('user_calendars').document(doc_id)
        doc = doc_ref.get()

        if doc.exists:
            calendar_data = doc.to_dict()
            print(f"✅ Document exists")
            print(f"   calendar_connected: {calendar_data.get('calendar_connected', 'NOT SET')}")
            print(f"   google_access_token: {'✅' if calendar_data.get('google_access_token') else '❌'}")
            print(f"   google_refresh_token: {'✅' if calendar_data.get('google_refresh_token') else '❌'}")

            # Fix the calendar_connected flag
            print(f"\n🔧 Setting calendar_connected to True...")
            doc_ref.update({"calendar_connected": True})
            print(f"✅ Calendar connection flag fixed!")

            # Verify the fix
            print(f"\n🔍 Verifying the fix...")
            tokens = await db.get_calendar_tokens(user_identifier)
            if tokens:
                print(f"✅ SUCCESS: Calendar connection is now working!")
                print(f"   Access token exists: {'✅' if tokens.get('access_token') else '❌'}")
                print(f"   Refresh token exists: {'✅' if tokens.get('refresh_token') else '❌'}")
                return True
            else:
                print(f"❌ FAILED: Calendar connection still not working")
                return False

        else:
            print(f"❌ Document does not exist in user_calendars collection")
            return False

    except Exception as e:
        print(f"❌ Error fixing calendar connection: {e}")
        return False

def main():
    """Main fix function"""
    user_identifier = "tg_1080912561"

    print(f"🔧 Fixing calendar connection for user: {user_identifier}")
    print("This will set the calendar_connected flag to True")

    # Run async fix
    success = asyncio.run(fix_calendar_connection(user_identifier))

    if success:
        print("\n" + "=" * 60)
        print("🎉 SUCCESS! The calendar connection has been fixed!")
        print("The user should now see 'calendar: connected' when they send /status")
        print("\n📋 Next steps for the user:")
        print("1. Open Telegram")
        print("2. Send /status to verify the connection shows as 'Connected'")
        print("3. Try sending a calendar image to test full functionality")
    else:
        print("\n" + "=" * 60)
        print("❌ FAILED to fix the calendar connection")
        print("The user may need to send /disconnect then /connect again")

if __name__ == "__main__":
    main()
