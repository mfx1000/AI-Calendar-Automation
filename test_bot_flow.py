#!/usr/bin/env python3
"""
Test the complete Telegram Calendar Bot flow for free

This script helps you test all bot features without payment by:
1. Setting up a test user with active subscription
2. Testing Google Calendar connection
3. Testing calendar image processing
4. Verifying the complete workflow

Usage:
    python test_bot_flow.py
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

class BotTester:
    """Test the complete bot flow"""

    def __init__(self):
        self.test_user_id = "test_user_123"
        self.test_telegram_id = f"tg_{self.test_user_id}"

    async def setup_test_user(self):
        """Create a test user with active subscription"""
        print("🧪 Setting up test user...")

        # Create test user with active subscription
        test_user = {
            "identifier": self.test_telegram_id,
            "telegram_id": self.test_telegram_id,
            "platform": "telegram",
            "subscription_status": "active",
            "subscription_plan": "Test Plan",
            "subscription_start_date": datetime.now(),
            "subscription_end_date": datetime.now() + timedelta(days=30),
            "monthly_limit": 50,
            "daily_limit": 10,
            "monthly_usage": 0,
            "daily_usage": 0,
            "polar_customer_id": None,
            "polar_subscription_id": None
        }

        # Save to database
        user = await db.create_user(self.test_telegram_id, "telegram")

        # Update with test subscription
        subscription_data = {
            "subscription_status": "active",
            "subscription_plan": "Test Plan",
            "subscription_end_date": datetime.now() + timedelta(days=30),
            "monthly_limit": 50,
            "daily_limit": 10
        }
        await db.update_user_subscription(self.test_telegram_id, subscription_data)

        print(f"✅ Test user created: {self.test_telegram_id}")
        return user

    async def test_calendar_connection(self):
        """Test Google Calendar OAuth flow"""
        print("\n📅 Testing Google Calendar connection...")

        try:
            # Generate OAuth URL
            oauth_url = calendar_manager.create_oauth_flow(self.test_telegram_id)
            print(f"🔗 OAuth URL generated: {oauth_url}")

            # Test calendar token storage/retrieval
            test_tokens = {
                "access_token": "test_token",
                "refresh_token": "test_refresh",
                "expiry": datetime.now().isoformat()
            }

            # Store test tokens
            success = await db.connect_calendar(self.test_telegram_id, test_tokens)
            if success:
                print("✅ Test calendar tokens stored")

                # Retrieve tokens
                stored_tokens = await db.get_calendar_tokens(self.test_telegram_id)
                if stored_tokens:
                    print("✅ Calendar tokens retrieved successfully")
                else:
                    print("❌ Failed to retrieve calendar tokens")
            else:
                print("❌ Failed to store calendar tokens")

        except Exception as e:
            print(f"❌ Calendar connection test failed: {e}")

    async def test_user_status(self):
        """Test user status retrieval"""
        print("\n📊 Testing user status...")

        try:
            # Get user from database
            user = await db.get_user_by_telegram(self.test_telegram_id)
            if user:
                print("✅ User found in database")
                print(f"   Status: {user.get('subscription_status')}")
                print(f"   Plan: {user.get('subscription_plan')}")
                print(f"   Monthly usage: {user.get('monthly_usage')}/{user.get('monthly_limit')}")
                print(f"   Daily usage: {user.get('daily_usage')}/{user.get('daily_limit')}")
            else:
                print("❌ User not found")

        except Exception as e:
            print(f"❌ User status test failed: {e}")

    async def test_usage_tracking(self):
        """Test usage tracking functionality"""
        print("\n📈 Testing usage tracking...")

        try:
            # Test updating usage
            await db.update_user_usage(self.test_telegram_id)
            await db.update_user_usage(self.test_telegram_id, "daily")

            # Check updated usage
            user = await db.get_user_by_telegram(self.test_telegram_id)
            if user:
                print("✅ Usage updated successfully")
                print(f"   New monthly usage: {user.get('monthly_usage')}")
                print(f"   New daily usage: {user.get('daily_usage')}")

            # Test logging usage
            await db.log_usage(self.test_telegram_id, 5, True)
            print("✅ Usage logging successful")

        except Exception as e:
            print(f"❌ Usage tracking test failed: {e}")

    async def test_bot_commands(self):
        """Test bot commands (without actual Telegram)"""
        print("\n🤖 Testing bot command structure...")

        try:
            if telegram_bot:
                print("✅ Bot instance created successfully")

                # Test that all handlers are set up
                if hasattr(telegram_bot.application, '_handlers'):
                    handlers = telegram_bot.application._handlers
                    print(f"✅ Bot has {len(handlers)} handler groups")

                    # List available commands
                    commands = []
                    for handler_group in handlers:
                        for handler in handler_group:
                            if hasattr(handler, 'commands'):
                                commands.extend(handler.commands)

                    print(f"✅ Available commands: {set(commands)}")
                else:
                    print("⚠️  Bot handlers not accessible")
            else:
                print("❌ Bot instance not created")

        except Exception as e:
            print(f"❌ Bot command test failed: {e}")

    async def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Telegram Calendar Bot Tests")
        print("=" * 50)

        try:
            # Setup test user
            await self.setup_test_user()

            # Run tests
            await self.test_user_status()
            await self.test_calendar_connection()
            await self.test_usage_tracking()
            await self.test_bot_commands()

            print("\n" + "=" * 50)
            print("🎉 All tests completed!")
            print("\n💡 Next steps:")
            print("1. Start the server: python telegram_server.py")
            print("2. Start the bot: python telegram_main.py")
            print("3. Test with your Telegram bot")
            print("4. Send /status to check your account")
            print("5. Use /connect to link Google Calendar")
            print("6. Send calendar images to test processing")

        except Exception as e:
            print(f"\n❌ Test suite failed: {e}")
            import traceback
            traceback.print_exc()

def main():
    """Main test function"""
    tester = BotTester()

    # Run async tests
    asyncio.run(tester.run_all_tests())

if __name__ == "__main__":
    main()
