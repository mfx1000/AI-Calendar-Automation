#!/usr/bin/env python3
"""
Debug the OAuth callback process to identify the calendar connection issue

This script tests the complete OAuth callback flow to see where the connection
might be failing.
"""

import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import components
from database import db
from google_calendar import calendar_manager

class OAuthCallbackDebugger:
    """Debug the OAuth callback process"""

    def __init__(self):
        self.test_user_id = "test_user_123"
        self.test_telegram_id = f"tg_{self.test_user_id}"

    async def test_oauth_callback_flow(self):
        """Test the complete OAuth callback flow"""
        print("🔍 Testing OAuth callback flow...")
        print("=" * 50)

        # Step 1: Create test user
        print("\n1️⃣ Creating test user...")
        user = await db.create_user(self.test_telegram_id, "telegram")
        print(f"✅ Created user: {user}")

        # Step 2: Generate OAuth URL
        print("\n2️⃣ Generating OAuth URL...")
        try:
            oauth_url = calendar_manager.create_oauth_flow(self.test_telegram_id)
            print(f"✅ OAuth URL: {oauth_url[:100]}...")
        except Exception as e:
            print(f"❌ Failed to generate OAuth URL: {e}")
            return

        # Step 3: Simulate OAuth callback with mock tokens
        print("\n3️⃣ Simulating OAuth callback...")

        # Mock tokens that would come from Google
        mock_code = "mock_auth_code_12345"

        # Mock credentials that would be returned by Google
        mock_credentials = type('MockCredentials', (), {
            'token': 'ya29.mock_access_token',
            'refresh_token': '1//mock_refresh_token',
            'expiry': datetime.now().replace(hour=datetime.now().hour + 1)  # 1 hour from now
        })()

        # Manually test the callback logic
        try:
            print(f"📝 Testing callback for identifier: {self.test_telegram_id}")

            # Test the token storage directly
            tokens = {
                'access_token': mock_credentials.token,
                'refresh_token': mock_credentials.refresh_token,
                'expiry': mock_credentials.expiry.isoformat() if mock_credentials.expiry else None,
                'token_type': 'Bearer'
            }

            success = await db.connect_calendar(self.test_telegram_id, tokens)
            print(f"📦 Token storage result: {success}")

            if success:
                # Step 4: Test token retrieval
                print("\n4️⃣ Testing token retrieval...")
                stored_tokens = await db.get_calendar_tokens(self.test_telegram_id)
                print(f"📖 Retrieved tokens: {stored_tokens is not None}")

                if stored_tokens:
                    print(f"   Access token exists: {'access_token' in stored_tokens}")
                    print(f"   Refresh token exists: {'refresh_token' in stored_tokens}")
                    print(f"   Token keys: {list(stored_tokens.keys())}")

                    # Check the calendar_connected flag
                    doc_id = self.test_telegram_id.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
                    doc_ref = db.db.collection('user_calendars').document(doc_id)
                    doc = doc_ref.get()

                    if doc.exists:
                        calendar_data = doc.to_dict()
                        print(f"   calendar_connected flag: {calendar_data.get('calendar_connected', 'NOT SET')}")

                else:
                    print("❌ No tokens retrieved from database")

                    # Debug: Check if document exists
                    doc_id = self.test_telegram_id.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
                    doc_ref = db.db.collection('user_calendars').document(doc_id)
                    doc = doc_ref.get()
                    print(f"   Document exists in database: {doc.exists}")

                    if doc.exists:
                        calendar_data = doc.to_dict()
                        print(f"   Document data: {calendar_data}")

            # Step 5: Test the connection status check (like the bot does)
            print("\n5️⃣ Testing connection status check...")
            calendar_tokens = await db.get_calendar_tokens(self.test_telegram_id)
            connection_status = "✅ Connected" if calendar_tokens else "❌ Not Connected"
            print(f"📊 Connection status: {connection_status}")

        except Exception as e:
            print(f"❌ OAuth callback test failed: {e}")
            import traceback
            traceback.print_exc()

    async def test_real_oauth_callback(self):
        """Test the real OAuth callback method"""
        print("\n🔧 Testing real OAuth callback method...")
        print("=" * 50)

        try:
            # This would normally be called by the FastAPI endpoint
            # Let's simulate what happens in telegram_server.py

            mock_code = "test_code_123"
            user_id = self.test_telegram_id

            print(f"🎯 Calling handle_oauth_callback with code: {mock_code}, user_id: {user_id}")

            # Call the actual method
            success = await calendar_manager.handle_oauth_callback(mock_code, user_id)

            print(f"📞 OAuth callback result: {success}")

            if success:
                # Check if tokens were stored
                tokens = await db.get_calendar_tokens(user_id)
                print(f"💾 Tokens stored after callback: {tokens is not None}")

                if tokens:
                    print(f"   Token keys: {list(tokens.keys())}")

                    # Check the document in database
                    doc_id = user_id.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
                    doc_ref = db.db.collection('user_calendars').document(doc_id)
                    doc = doc_ref.get()

                    if doc.exists:
                        calendar_data = doc.to_dict()
                        print(f"   Full document: {calendar_data}")
                        print(f"   calendar_connected: {calendar_data.get('calendar_connected')}")

            else:
                print("❌ OAuth callback returned False")

        except Exception as e:
            print(f"❌ Real OAuth callback test failed: {e}")
            import traceback
            traceback.print_exc()

    async def run_debug_tests(self):
        """Run all debug tests"""
        print("🚀 Starting OAuth Callback Debug Tests")
        print("=" * 60)

        try:
            await self.test_oauth_callback_flow()
            await self.test_real_oauth_callback()

            print("\n" + "=" * 60)
            print("🎉 Debug tests completed!")
            print("\n🔍 Potential issues to check:")
            print("1. Is the OAuth callback URL correctly configured in Google Cloud Console?")
            print("2. Is the redirect_uri in .env matching the Google Console settings?")
            print("3. Are there any errors in the server logs during OAuth callback?")
            print("4. Is the ngrok tunnel still active and accessible?")

        except Exception as e:
            print(f"\n❌ Debug tests failed: {e}")
            import traceback
            traceback.print_exc()

def main():
    """Main debug function"""
    debugger = OAuthCallbackDebugger()
    asyncio.run(debugger.run_debug_tests())

if __name__ == "__main__":
    main()
