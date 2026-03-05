#!/usr/bin/env python3
"""
Complete OAuth Flow Test - Simulates the real user experience

This script tests the complete OAuth flow from the user's perspective:
1. User starts with no calendar connection
2. User initiates OAuth flow (/connect command)
3. User completes OAuth and returns (simulated)
4. User checks status (/status command)
5. User tries to process an image

Usage:
    python test_oauth_flow_complete.py
"""

import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import bot components
from database import db
from telegram_bot import telegram_bot
from google_calendar import calendar_manager

class CompleteOAuthFlowTester:
    """Test the complete OAuth flow from user perspective"""

    def __init__(self):
        self.test_user_id = "test_user_123"
        self.test_telegram_id = f"tg_{self.test_user_id}"

    async def simulate_user_experience(self):
        """Simulate the complete user experience"""
        print("👤 Starting Complete OAuth Flow Test")
        print("=" * 60)

        # Step 1: User starts with no calendar connection
        print("\n1️⃣ User starts with no calendar connection")
        await self.setup_user_with_subscription()

        # Check initial status (should be "Not Connected")
        print("\n📊 Checking initial status...")
        await self.check_user_status()

        # Step 2: User clicks /connect
        print("\n2️⃣ User initiates OAuth flow...")
        await self.simulate_connect_command()

        # Step 3: User completes OAuth (simulate successful callback)
        print("\n3️⃣ Simulating successful OAuth completion...")
        await self.simulate_successful_oauth_callback()

        # Step 4: User checks status again (should now be "Connected")
        print("\n4️⃣ User checks status after OAuth...")
        await self.check_user_status()

        # Step 5: User tries to process an image
        print("\n5️⃣ User tries to process calendar image...")
        await self.simulate_image_processing()

        print("\n" + "=" * 60)
        print("🎉 Complete OAuth flow test finished!")
        print("\n📝 If the status shows 'Connected' after step 3, the fix is working!")

    async def setup_user_with_subscription(self):
        """Set up user with active subscription"""
        print(f"👤 Setting up user: {self.test_telegram_id}")

        # Create user with active subscription
        user = await db.create_user(self.test_telegram_id, "telegram")

        # Update subscription to active
        subscription_data = {
            "subscription_status": "active",
            "subscription_plan": "monthly",
            "subscription_end_date": datetime.now() + timedelta(days=30),
            "monthly_limit": 50,
            "daily_limit": 10
        }
        await db.update_user_subscription(self.test_telegram_id, subscription_data)

        print("✅ User created with active subscription")

    async def check_user_status(self):
        """Check user's current status (like /status command)"""
        try:
            db_user = await db.get_user_by_telegram(self.test_telegram_id)
            if not db_user:
                print("❌ User not found")
                return

            # Get calendar status
            calendar_tokens = await db.get_calendar_tokens(self.test_telegram_id)
            calendar_status = "✅ Connected" if calendar_tokens else "❌ Not Connected"

            # Format status message (like the bot does)
            subscription_plan = db_user.get("subscription_plan", "None")
            monthly_usage = db_user.get("monthly_usage", 0)
            monthly_limit = db_user.get("monthly_limit", 0)
            daily_usage = db_user.get("daily_usage", 0)
            daily_limit = db_user.get("daily_limit", 0)

            print(f"""
📊 User Account Status:
💼 Plan: {subscription_plan}
📅 Usage: {monthly_usage}/{monthly_limit} this month
🗓️ Daily: {daily_usage}/{daily_limit} today
📱 Calendar: {calendar_status}
""")

        except Exception as e:
            print(f"❌ Error checking status: {e}")

    async def simulate_connect_command(self):
        """Simulate user clicking /connect command"""
        print("🔗 Simulating /connect command...")

        try:
            # Generate OAuth URL (like the bot does)
            oauth_url = calendar_manager.create_oauth_flow(self.test_telegram_id)
            print(f"✅ OAuth URL generated successfully")
            print(f"   URL: {oauth_url[:80]}...")

            print("🔄 User would now click the link and authorize with Google...")

        except Exception as e:
            print(f"❌ Error generating OAuth URL: {e}")

    async def simulate_successful_oauth_callback(self):
        """Simulate successful OAuth callback with real token storage"""
        print("🔄 Simulating successful OAuth callback...")

        # Create realistic mock tokens (like what Google would provide)
        mock_tokens = {
            'access_token': 'ya29.a0AfH6SMBfake_access_token_here',
            'refresh_token': '1//fake_refresh_token_here',
            'expiry': datetime.now().isoformat(),
            'token_type': 'Bearer'
        }

        print("💾 Storing OAuth tokens...")

        # Store tokens using the same method as the real OAuth callback
        success = await db.connect_calendar(self.test_telegram_id, mock_tokens)

        if success:
            print("✅ OAuth tokens stored successfully")

            # Verify the tokens were stored correctly
            stored_tokens = await db.get_calendar_tokens(self.test_telegram_id)
            if stored_tokens:
                print("✅ Token verification successful")
                print(f"   Access token: {'✅' if stored_tokens.get('access_token') else '❌'}")
                print(f"   Refresh token: {'✅' if stored_tokens.get('refresh_token') else '❌'}")
            else:
                print("❌ Token verification failed")
        else:
            print("❌ Failed to store OAuth tokens")

    async def simulate_image_processing(self):
        """Simulate user sending a calendar image"""
        print("🖼️ Simulating calendar image processing...")

        try:
            # Check if user has calendar connection (like the bot does)
            calendar_tokens = await db.get_calendar_tokens(self.test_telegram_id)

            if not calendar_tokens:
                print("❌ No calendar connection found - would prompt user to connect")
                return

            print("✅ Calendar connection verified")
            print("🔄 Would proceed with image processing and calendar event creation...")

        except Exception as e:
            print(f"❌ Error during image processing simulation: {e}")

    async def test_edge_cases(self):
        """Test edge cases that might cause issues"""
        print("\n🔍 Testing edge cases...")
        print("=" * 40)

        # Test 1: User with expired tokens
        print("\n🧪 Test 1: Simulating expired tokens")
        expired_tokens = {
            'access_token': 'ya29.expired_token',
            'refresh_token': None,  # No refresh token
            'expiry': datetime.now() - timedelta(hours=1),  # Already expired
            'token_type': 'Bearer'
        }

        success = await db.connect_calendar(self.test_telegram_id, expired_tokens)
        if success:
            stored_tokens = await db.get_calendar_tokens(self.test_telegram_id)
            if stored_tokens:
                print("⚠️ Expired tokens were stored and retrieved")
                print("   This might cause issues when actually using the calendar")
            else:
                print("✅ Expired tokens were not retrieved (good)")

        # Test 2: Invalid identifier format
        print("\n🧪 Test 2: Testing identifier cleanup")
        test_identifiers = [
            "tg_123456789",  # Normal format
            "+1234567890",   # Phone number format
            "user-with-dashes",  # With dashes
            "user with spaces"   # With spaces
        ]

        for identifier in test_identifiers:
            clean_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            print(f"   '{identifier}' -> '{clean_id}'")

        # Reset to working state
        print("\n🔄 Resetting to working state...")
        await self.simulate_successful_oauth_callback()

def main():
    """Main test function"""
    tester = CompleteOAuthFlowTester()

    # Run async tests
    asyncio.run(tester.simulate_user_experience())

    print("\n" + "=" * 60)
    print("📋 Next Steps to Verify the Fix:")
    print("1. Start the server: python telegram_server.py")
    print("2. Start the bot: python telegram_main.py")
    print("3. In Telegram, send /start to initialize")
    print("4. Send /status to check current state")
    print("5. Send /connect to get OAuth link")
    print("6. Complete OAuth flow in browser")
    print("7. Return to Telegram and send /status again")
    print("8. If it shows 'Connected', the fix worked!")
    print("9. Try sending a calendar image to test full functionality")

if __name__ == "__main__":
    main()
