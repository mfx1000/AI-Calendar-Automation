#!/usr/bin/env python3
"""
Debug the complete OAuth callback flow

This script tests the OAuth callback endpoint and checks for issues.
"""

import asyncio
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import components
from database import db

class OAuthCallbackFlowDebugger:
    """Debug the OAuth callback flow"""

    def __init__(self, user_identifier: str):
        self.user_id = user_identifier
        self.base_url = "https://d8a4aabead8d.ngrok-free.app"  # From .env
        self.callback_url = f"{self.base_url}/auth/google/callback"

    async def test_oauth_callback_endpoint(self):
        """Test the OAuth callback endpoint directly"""
        print("🔍 Testing OAuth callback endpoint...")
        print("=" * 60)

        # Step 1: Check if the server is running
        print("\n1️⃣ Checking server availability...")
        try:
            health_response = requests.get(f"{self.base_url}/health", timeout=5)
            if health_response.status_code == 200:
                print("✅ Server is running and healthy")
                health_data = health_response.json()
                print(f"   Status: {health_data.get('status')}")
            else:
                print(f"❌ Server health check failed: {health_response.status_code}")
                return
        except Exception as e:
            print(f"❌ Cannot reach server: {e}")
            print("💡 Make sure the server is running with: python telegram_server.py")
            return

        # Step 2: Test OAuth callback with mock data
        print("\n2️⃣ Testing OAuth callback endpoint...")

        # Mock OAuth callback parameters (like what Google would send)
        mock_params = {
            'code': 'mock_oauth_code_12345',
            'state': self.user_id,
            'scope': 'https://www.googleapis.com/auth/calendar.events https://www.googleapis.com/auth/userinfo.email openid',
            'authuser': '0',
            'prompt': 'consent'
        }

        try:
            print(f"🔄 Calling: {self.callback_url}")
            print(f"   State: {mock_params['state']}")
            print(f"   Code: {mock_params['code'][:20]}...")

            response = requests.get(self.callback_url, params=mock_params, timeout=10)

            print(f"📊 Response status: {response.status_code}")
            print(f"📄 Response content type: {response.headers.get('content-type', 'unknown')}")

            if 'text/html' in response.headers.get('content-type', ''):
                # Extract the title from HTML
                content = response.text
                if '<title>' in content and '</title>' in content:
                    title_start = content.find('<title>') + 7
                    title_end = content.find('</title>')
                    title = content[title_start:title_end]
                    print(f"📄 Page title: {title}")

                # Check if it's a success or error page
                if 'success' in content.lower() or 'connected' in content.lower():
                    print("✅ OAuth callback succeeded!")
                elif 'error' in content.lower() or 'failed' in content.lower():
                    print("❌ OAuth callback failed")
                    # Extract error message
                    if 'Error:' in content:
                        error_start = content.find('Error:')
                        error_end = content.find('<', error_start)
                        error_msg = content[error_start:error_end]
                        print(f"   Error: {error_msg}")
            else:
                print(f"📄 Response content: {response.text[:200]}...")

        except Exception as e:
            print(f"❌ Error calling OAuth callback: {e}")

        # Step 3: Check if tokens were stored
        print("\n3️⃣ Checking if tokens were stored...")
        tokens = await db.get_calendar_tokens(self.user_id)

        if tokens:
            print("✅ Tokens found in database!")
            print(f"   Access token: {'✅' if tokens.get('access_token') else '❌'}")
            print(f"   Refresh token: {'✅' if tokens.get('refresh_token') else '❌'}")
            print(f"   Expiry: {tokens.get('expiry', 'Not set')}")
        else:
            print("❌ No tokens found in database")
            print("   This indicates the OAuth callback failed")

    async def debug_oauth_flow(self):
        """Debug the complete OAuth flow"""
        print("\n🔧 Debugging complete OAuth flow...")
        print("=" * 50)

        # Step 1: Clear any existing tokens
        print("\n1️⃣ Clearing existing tokens...")
        tokens = await db.get_calendar_tokens(self.user_id)
        if tokens:
            await db.disconnect_calendar(self.user_id)
            print("✅ Existing tokens cleared")
        else:
            print("✅ No existing tokens found")

        # Step 2: Generate OAuth URL
        print("\n2️⃣ Generating OAuth URL...")
        from google_calendar import calendar_manager

        try:
            oauth_url = calendar_manager.create_oauth_flow(self.user_id)
            print("✅ OAuth URL generated successfully")
            print(f"   URL: {oauth_url[:100]}...")

            # Extract state parameter from URL
            if 'state=' in oauth_url:
                state_start = oauth_url.find('state=') + 6
                state_end = oauth_url.find('&', state_start)
                if state_end == -1:
                    state_end = len(oauth_url)
                state_param = oauth_url[state_start:state_end]
                print(f"   State parameter: {state_param}")

                if state_param == self.user_id:
                    print("✅ State parameter matches user identifier")
                else:
                    print(f"❌ State parameter mismatch: expected {self.user_id}, got {state_param}")
            else:
                print("❌ No state parameter found in OAuth URL")

        except Exception as e:
            print(f"❌ Error generating OAuth URL: {e}")

        # Step 3: Test the callback endpoint
        print("\n3️⃣ Testing callback endpoint...")
        await self.test_oauth_callback_endpoint()

    async def check_server_logs(self):
        """Check what the server logs show"""
        print("\n📋 Checking server logs...")
        print("=" * 30)

        print("💡 To see detailed server logs:")
        print("1. Make sure the server is running in another terminal")
        print("2. Complete the OAuth flow in your browser")
        print("3. Check the server terminal for detailed logs")
        print("4. Look for lines starting with 🔑, ✅, or ❌")

        print("\n🔍 Expected server log sequence:")
        print("   🔑 Processing OAuth callback for tg_1080912561")
        print("   🔄 Exchanging authorization code for tokens...")
        print("   ✅ Credentials obtained successfully")
        print("   💾 Storing tokens for tg_1080912561...")
        print("   📦 Database storage result: True")
        print("   ✅ Token verification successful")

    def provide_debugging_instructions(self):
        """Provide detailed debugging instructions"""
        print("\n🛠️  Debugging Instructions:")
        print("=" * 40)

        instructions = """
1. START THE SERVER:
   Open a new terminal and run:
   python telegram_server.py

2. TEST OAUTH FLOW:
   In Telegram, send: /connect
   Click the OAuth link
   Complete the Google sign-in
   Return to Telegram

3. CHECK SERVER LOGS:
   Look in the server terminal for:
   - 🔑 Processing OAuth callback...
   - Any error messages starting with ❌
   - Success messages starting with ✅

4. COMMON ISSUES TO CHECK:
   - Is ngrok tunnel still active? (d8a4aabead8d.ngrok-free.app)
   - Is the redirect_uri correct in .env?
   - Is the Google Cloud Console OAuth redirect URI correct?
   - Are there any firewall/proxy issues?

5. IF OAUTH CALLBACK FAILS:
   - Check the exact error message in server logs
   - Verify the authorization code is valid
   - Ensure the state parameter matches

6. IF TOKENS AREN'T STORED:
   - Check Firebase/Firestore connectivity
   - Verify encryption key is correct
   - Check user permissions in database

7. TEST THE FIX:
   After completing OAuth, send /status
   Should show: calendar: connected ✅
   """

        print(instructions)

def main():
    """Main debug function"""
    user_identifier = "tg_1080912561"

    print("🔍 Debugging OAuth Callback Flow")
    print("=" * 50)
    print(f"User: {user_identifier}")
    print(f"Server: https://d8a4aabead8d.ngrok-free.app")

    debugger = OAuthCallbackFlowDebugger(user_identifier)

    # Run the debug
    asyncio.run(debugger.debug_oauth_flow())
    asyncio.run(debugger.check_server_logs())
    debugger.provide_debugging_instructions()

    print("\n" + "=" * 50)
    print("🎯 NEXT STEPS:")
    print("1. Follow the debugging instructions above")
    print("2. Complete the OAuth flow in Telegram")
    print("3. Check server logs for any errors")
    print("4. Let me know what errors you see (if any)")
    print("5. I'll provide specific fixes based on the error messages")

if __name__ == "__main__":
    main()
