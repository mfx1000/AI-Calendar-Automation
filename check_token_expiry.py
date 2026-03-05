#!/usr/bin/env python3
"""
Check and fix token expiry issues

This script checks the exact token expiry data and fixes any issues.
"""

import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import database
from database import db

async def check_token_expiry_details(user_identifier: str):
    """Check the exact token expiry details"""
    print(f"🔍 Checking token expiry details for user: {user_identifier}")
    print("=" * 60)

    # Get the raw document
    doc_id = user_identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
    from database import db as db_instance
    doc_ref = db_instance.db.collection('user_calendars').document(doc_id)
    doc = doc_ref.get()

    if doc.exists:
        calendar_data = doc.to_dict()
        print("📄 Raw document data:")
        print(f"   google_token_expiry: {calendar_data.get('google_token_expiry')}")
        print(f"   google_access_token exists: {'✅' if calendar_data.get('google_access_token') else '❌'}")
        print(f"   google_refresh_token exists: {'✅' if calendar_data.get('google_refresh_token') else '❌'}")

        # Check if expiry is in the past or future
        expiry_str = calendar_data.get('google_token_expiry')
        if expiry_str:
            try:
                expiry = datetime.fromisoformat(expiry_str.replace('Z', '+00:00'))
                now = datetime.now(expiry.tzinfo)
                print(f"   Expiry datetime: {expiry}")
                print(f"   Current datetime: {now}")
                print(f"   Time difference: {expiry - now}")
                print(f"   Is expired: {'❌ YES' if expiry < now else '✅ NO'}")
            except Exception as e:
                print(f"❌ Error parsing expiry: {e}")

        # Check token length (should be reasonable)
        access_token = calendar_data.get('google_access_token')
        refresh_token = calendar_data.get('google_refresh_token')

        if access_token:
            # Decrypt to check actual length
            try:
                decrypted_access = db_instance.cipher.decrypt(access_token.encode()).decode()
                print(f"   Access token length: {len(decrypted_access)}")
                print(f"   Access token preview: {decrypted_access[:20]}...")
            except Exception as e:
                print(f"❌ Error decrypting access token: {e}")

        if refresh_token:
            try:
                decrypted_refresh = db_instance.cipher.decrypt(refresh_token.encode()).decode()
                print(f"   Refresh token length: {len(decrypted_refresh)}")
                print(f"   Refresh token preview: {decrypted_refresh[:20]}...")
            except Exception as e:
                print(f"❌ Error decrypting refresh token: {e}")

    else:
        print("❌ Document does not exist")

async def fix_token_expiry(user_identifier: str):
    """Fix token expiry by forcing a new OAuth flow"""
    print(f"\n🔧 Fixing token expiry for user: {user_identifier}")
    print("=" * 50)

    # Set calendar_connected to False to force new OAuth
    doc_id = user_identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
    from database import db as db_instance
    doc_ref = db_instance.db.collection('user_calendars').document(doc_id)

    doc_ref.update({"calendar_connected": False})
    print("✅ Set calendar_connected to False")

    print("\n📋 Next steps for user:")
    print("1. Send /disconnect in Telegram (optional, but recommended)")
    print("2. Send /connect to get new OAuth link")
    print("3. Complete OAuth flow in browser")
    print("4. Test calendar functionality again")
    print("\n💡 This will get fresh, valid tokens from Google")

def main():
    """Main function"""
    user_identifier = "tg_1080912561"

    print("🔍 Checking token expiry details...")
    asyncio.run(check_token_expiry_details(user_identifier))

    print("\n" + "=" * 60)
    print("🔧 Applying fix...")
    asyncio.run(fix_token_expiry(user_identifier))

if __name__ == "__main__":
    main()
