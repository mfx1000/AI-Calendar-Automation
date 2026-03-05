#!/usr/bin/env python3
"""
Debug the OAuth issue for a specific user

This script helps debug why the calendar connection is not working for a specific user.
"""

import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import components
from database import db
from google_calendar import calendar_manager

class UserOAuthDebugger:
    """Debug OAuth issues for a specific user"""

    def __init__(self, user_identifier: str):
        self.user_id = user_identifier  # e.g., "tg_1080912561"

    async def debug_user_oauth_status(self):
        """Debug the OAuth status for the specific user"""
        print("🔍 Debugging OAuth status for user:", self.user_id)
        print("=" * 60)

        # Step 1: Check if user exists
        print("\n1️⃣ Checking if user exists...")
        user = await db.get_user_by_telegram(self.user_id)
        if user:
            print(f"✅ User found: {user.get('identifier')}")
            print(f"   Platform: {user.get('platform')}")
            print(f"   Subscription status: {user.get('subscription_status')}")
        else:
            print(f"❌ User not found in database")
            return

        # Step 2: Check calendar tokens
        print("\n2️⃣ Checking calendar tokens...")
        tokens = await db.get_calendar_tokens(self.user_id)

        if tokens:
            print(f"✅ Tokens found in database")
            print(f"   Access token exists: {'✅' if tokens.get('access_token') else '❌'}")
            print(f"   Refresh token exists: {'✅' if tokens.get('refresh_token') else '❌'}")
            print(f"   Expiry: {tokens.get('expiry', 'Not set')}")

            # Check if tokens are expired
            if tokens.get('expiry'):
                expiry = datetime.fromisoformat(tokens['expiry'])
                now = datetime.now()
                if expiry < now:
                    print(f"⚠️  Access token is expired (expired {now - expiry})")
                else:
                    print(f"✅ Access token is valid (expires in {expiry - now})")
        else:
            print(f"❌ No tokens found - calendar not connected")

        # Step 3: Check the raw database document
        print("\n3️⃣ Checking raw database document...")
        try:
            # Clean the identifier for database lookup
            doc_id = self.user_id.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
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
                print(f"   google_token_expiry: {calendar_data.get('google_token_expiry', 'NOT SET')}")
                print(f"   created_at: {calendar_data.get('created_at', 'NOT SET')}")
                print(f"   updated_at: {calendar_data.get('updated_at', 'NOT SET')}")
            else:
                print(f"❌ Document does not exist in user_calendars collection")

        except Exception as e:
            print(f"❌ Error checking raw document: {e}")

        # Step 4: Test OAuth flow simulation
        print("\n4️⃣ Testing OAuth flow simulation...")
        await self.simulate_oauth_for_user()

        # Step 5: Recommendations
        print("\n5️⃣ Recommendations:")
        if not tokens:
            print("   ❌ No tokens found - user needs to complete OAuth flow")
            print("   🔗 User should send /connect and complete the OAuth process")
        elif tokens.get('expiry') and datetime.fromisoformat(tokens['expiry']) < datetime.now():
            print("   ⚠️  Tokens are expired - user needs to reconnect")
            print("   🔗 User should send /disconnect then /connect")
        else:
            print("   ❓ Tokens exist but not being retrieved properly")
            print("   🔧 This might be a bug in the token retrieval logic")

    async def simulate_oauth_for_user(self):
        """Simulate completing OAuth for this user"""
        print(f"🔄 Simulating OAuth completion for {self.user_id}...")

        # Create mock tokens like Google would provide
        mock_tokens = {
            'access_token': 'ya29.mock_access_token_for_debugging',
            'refresh_token': '1//mock_refresh_token_for_debugging',
            'expiry': datetime.now().isoformat(),
            'token_type': 'Bearer'
        }

        try:
            # Store tokens
            success = await db.connect_calendar(self.user_id, mock_tokens)
            if success:
                print(f"✅ Mock tokens stored successfully")

                # Verify they can be retrieved
                stored_tokens = await db.get_calendar_tokens(self.user_id)
                if stored_tokens:
                    print(f"✅ Mock tokens can be retrieved")
                    print(f"   Connection status should now be: ✅ Connected")

                    # Clean up - remove the mock tokens
                    print(f"🧹 Cleaning up mock tokens...")
                    await db.disconnect_calendar(self.user_id)
                    print(f"✅ Mock tokens removed")
                else:
                    print(f"❌ Mock tokens could not be retrieved")
            else:
                print(f"❌ Failed to store mock tokens")

        except Exception as e:
            print(f"❌ Error in OAuth simulation: {e}")

    async def fix_calendar_connection(self):
        """Attempt to fix the calendar connection issue"""
        print(f"🔧 Attempting to fix calendar connection for {self.user_id}...")
        print("=" * 60)

        # Check current status
        tokens = await db.get_calendar_tokens(self.user_id)

        if tokens:
            print(f"✅ Tokens already exist - checking if they're working...")

            # Test if we can get valid credentials
            credentials = await calendar_manager.get_valid_credentials(self.user_id)
            if credentials:
                print(f"✅ Credentials are valid")

                # Make sure calendar_connected flag is set to True
                doc_id = self.user_id.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
                from database import db as db_instance
                doc_ref = db_instance.db.collection('user_calendars').document(doc_id)
                doc_ref.update({"calendar_connected": True})

                print(f"✅ Calendar connection flag set to True")
                return True
            else:
                print(f"❌ Credentials are invalid - tokens might be expired")
                print(f"🔗 User should send /disconnect then /connect to refresh tokens")
                return False
        else:
            print(f"❌ No tokens found - user needs to complete OAuth flow")
            print(f"🔗 User should send /connect in Telegram")
            return False

def main():
    """Main debug function"""
    # Use the user's identifier from the log output
    user_identifier = "tg_1080912561"

    print(f"🔍 Debugging OAuth for user: {user_identifier}")
    print("This will help identify why calendar connection is not working")

    debugger = UserOAuthDebugger(user_identifier)

    # Run async debug
    asyncio.run(debugger.debug_user_oauth_status())

    print("\n" + "=" * 60)
    print("🔧 Running fix attempt...")
    asyncio.run(debugger.fix_calendar_connection())

if __name__ == "__main__":
    main()
