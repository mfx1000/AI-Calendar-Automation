"""
Test script to validate usage tracking and reset functionality for Telegram bot
"""

import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file BEFORE importing database
load_dotenv()

# Now import database after environment is loaded
from database import db

async def test_usage_tracking():
    """Test usage tracking for Telegram users"""
    print("🧪 Testing Usage Tracking for Telegram Bot")
    print("=" * 50)

    # Test Telegram user identifier
    telegram_id = "tg_123456789"

    # Step 1: Create a test user
    print("1. Creating test Telegram user...")
    user_data = await db.create_user(telegram_id, "telegram")
    if user_data:
        print(f"✅ User created: {user_data}")
    else:
        print("❌ Failed to create user")
        return

    # Step 2: Update subscription to active
    print("\n2. Activating subscription...")
    subscription_data = {
        "subscription_status": "active",
        "subscription_plan": "monthly",
        "monthly_limit": 50,
        "daily_limit": 10,
        "subscription_start_date": datetime.utcnow().isoformat()
    }
    success = await db.update_user_subscription(telegram_id, subscription_data)
    if success:
        print("✅ Subscription activated")
    else:
        print("❌ Failed to activate subscription")
        return

    # Step 3: Test usage updates
    print("\n3. Testing usage updates...")

    # Update monthly usage
    success = await db.update_user_usage(telegram_id, "monthly")
    if success:
        print("✅ Monthly usage updated")
    else:
        print("❌ Failed to update monthly usage")

    # Update daily usage
    success = await db.update_user_usage(telegram_id, "daily")
    if success:
        print("✅ Daily usage updated")
    else:
        print("❌ Failed to update daily usage")

    # Step 4: Verify user data
    print("\n4. Verifying user data...")
    user = await db.get_user_by_telegram(telegram_id)
    if user:
        print(f"✅ User data: monthly_usage={user['monthly_usage']}, daily_usage={user['daily_usage']}")
    else:
        print("❌ Failed to retrieve user data")

    # Step 5: Test usage logging
    print("\n5. Testing usage logging...")
    success = await db.log_usage(telegram_id, 3, True, None)
    if success:
        print("✅ Usage logged successfully")
    else:
        print("❌ Failed to log usage")

    # Step 6: Test usage stats
    print("\n6. Testing usage stats...")
    stats = await db.get_usage_stats(telegram_id)
    if stats:
        print(f"✅ Usage stats: {stats}")
    else:
        print("❌ Failed to get usage stats")

    # Step 7: Test usage reset
    print("\n7. Testing usage reset...")
    success = await db.reset_usage_counts(telegram_id)
    if success:
        print("✅ Usage reset successfully")
    else:
        print("❌ Failed to reset usage")

    # Step 8: Verify reset
    print("\n8. Verifying reset...")
    user = await db.get_user_by_telegram(telegram_id)
    if user:
        print(f"✅ User data after reset: monthly_usage={user['monthly_usage']}, daily_usage={user['daily_usage']}")
    else:
        print("❌ Failed to retrieve user data after reset")

    print("\n" + "=" * 50)
    print("🎉 Usage tracking test completed!")

if __name__ == "__main__":
    # Set test environment variables if not set
    if not os.getenv("ENCRYPTION_KEY"):
        os.environ["ENCRYPTION_KEY"] = "test_key_for_development_only_not_secure"

    if not os.getenv("FIREBASE_CREDENTIALS_PATH"):
        print("⚠️  Warning: FIREBASE_CREDENTIALS_PATH not set. Using test mode.")

    asyncio.run(test_usage_tracking())
