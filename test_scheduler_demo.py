"""
Demo script showing how the automated usage reset scheduler works
"""

import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables from .env file BEFORE importing database
load_dotenv()

# Now import database after environment is loaded
from database import db
from scheduler import usage_scheduler

async def demo_scheduler_functionality():
    """Demonstrate how the automated scheduler works"""
    print("⏰ Automated Usage Reset Scheduler Demo")
    print("=" * 60)

    # Create test users with different subscription dates
    print("1. Setting up test users with different subscription dates...")

    test_users = [
        ("tg_1000001", "2025-01-15"),  # Subscribed on Jan 15
        ("tg_1000002", "2025-02-28"),  # Subscribed on Feb 28 (leap year handling)
        ("tg_1000003", "2025-08-01"),  # Subscribed on Aug 1 (current month)
    ]

    for user_id, sub_date in test_users:
        # Create user
        user_data = await db.create_user(user_id, "telegram")
        if user_data:
            print(f"✅ Created user: {user_id}")

            # Activate subscription with specific start date
            subscription_data = {
                "subscription_status": "active",
                "subscription_plan": "monthly",
                "monthly_limit": 50,
                "daily_limit": 10,
                "subscription_start_date": sub_date + "T10:00:00",
                "monthly_usage": 25,  # Simulate some usage
                "daily_usage": 5
            }
            await db.update_user_subscription(user_id, subscription_data)
            print(f"   - Subscription start: {sub_date}")
            print(f"   - Current usage: 25/50 monthly, 5/10 daily")

    print("\n2. Testing scheduler functionality...")

    # Test manual daily reset
    print("\n   🌅 Testing DAILY reset (runs every day at 00:00)...")
    success = await usage_scheduler.manual_reset_daily_usage()
    print(f"   Result: {'✅ Success' if success else '❌ Failed'}")

    # Verify daily reset worked
    for user_id, _ in test_users:
        user = await db.get_user_by_telegram(user_id)
        if user:
            print(f"   {user_id}: daily_usage reset to {user['daily_usage']}/10, monthly_usage preserved at {user['monthly_usage']}/50")

    # Test monthly reset logic
    print("\n   📅 Testing MONTHLY reset logic (runs every day at 01:00)...")

    # Simulate different dates to test monthly reset logic
    test_scenarios = [
        ("2025-02-15", "Mid February - User 1 (Jan 15 start) should reset"),
        ("2025-03-01", "March 1st - User 2 (Feb 28 start) should reset"),
        ("2025-08-15", "Mid August - User 3 (Aug 1 start) should NOT reset yet"),
    ]

    for test_date, description in test_scenarios:
        print(f"\n   Testing: {description}")
        print(f"   Simulating date: {test_date}")

        # Test each user against this date
        for user_id, sub_date in test_users:
            user = await db.get_user_by_telegram(user_id)

            # Temporarily modify the user's subscription date for testing
            original_date = user['subscription_start_date']
            user['subscription_start_date'] = test_date + "T10:00:00"

            # Test if monthly reset would trigger
            should_reset = await db.should_reset_monthly_usage(user_id)

            print(f"     {user_id}: {'✅ WOULD RESET' if should_reset else '❌ Would NOT reset'}")

            # Restore original date
            user['subscription_start_date'] = original_date

    print("\n3. How the scheduler actually works:")
    print("   ┌─────────────────────────────────────────────────────────────┐")
    print("   │                    SCHEDULER TIMELINE                       │")
    print("   ├─────────────────────────────────────────────────────────────┤")
    print("   │ 00:00 (Midnight)   →  Reset DAILY usage for ALL users       │")
    print("   │ 01:00 (1 AM)       →  Check MONTHLY reset for each user     │")
    print("   │                     →  Reset only users whose billing      │")
    print("   │                        cycle has completed                 │")
    print("   └─────────────────────────────────────────────────────────────┘")

    print("\n4. Monthly Reset Logic:")
    print("   • Each user has their own billing cycle based on subscription date")
    print("   • Monthly reset occurs on the SAME DAY of month as subscription")
    print("   • Handles edge cases (Feb 31 → Feb 28/29, leap years, etc.)")
    print("   • Only resets if user has been subscribed for at least 1 month")

    print("\n5. Integration Points:")
    print("   • Scheduler starts automatically with FastAPI server")
    print("   • Runs in background as long as server is running")
    print("   • Logs all activities to console")
    print("   • Can be manually triggered for testing")

    print("\n" + "=" * 60)
    print("🎉 Scheduler demo completed!")
    print("\n📝 Key Takeaways:")
    print("   • Daily reset: Every day at midnight (00:00)")
    print("   • Monthly reset: Every day at 01:00 (checks all users)")
    print("   • Individual cycles: Each user resets on their billing date")
    print("   • Automatic: No manual intervention needed")
    print("   • Reliable: Uses APScheduler for robust job scheduling")

if __name__ == "__main__":
    # Set test environment variables if not set
    if not os.getenv("ENCRYPTION_KEY"):
        os.environ["ENCRYPTION_KEY"] = "test_key_for_development_only_not_secure"

    asyncio.run(demo_scheduler_functionality())
