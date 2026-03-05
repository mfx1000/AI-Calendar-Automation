#!/usr/bin/env python3
"""
Debug Cancellation Issue

This script helps debug why the cancellation is failing
"""

import os
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def debug_cancellation():
    """Debug the cancellation issue"""
    print("🔍 Cancellation Debug")
    print("=" * 50)

    # Import required modules
    from database import db
    from payment_handler import payment_handler

    # Test with a real user ID (replace with actual user ID from your bot)
    test_user_id = "tg_1080912561"  # This should be a real user ID from your system

    print(f"Testing cancellation for user: {test_user_id}")
    print()

    # Step 1: Check if user exists in database
    print("1. Checking user in database...")
    try:
        user = await db.get_user_by_telegram(test_user_id)
        if user:
            print("   ✅ User found in database")
            print(f"   📋 User data keys: {list(user.keys())}")
            print(f"   💳 Subscription status: {user.get('subscription_status', 'N/A')}")
            print(f"   🆔 Customer ID: {user.get('polar_customer_id', 'N/A')}")
            print(f"   📝 Subscription ID: {user.get('polar_subscription_id', 'N/A')}")
            print(f"   📅 Plan: {user.get('subscription_plan', 'N/A')}")
        else:
            print("   ❌ User not found in database")
            print("   💡 This explains the 'No active subscription' error")
            return
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return

    # Step 2: Test the cancellation method directly
    print("\n2. Testing cancellation method...")
    try:
        result = await payment_handler.cancel_subscription(test_user_id, "telegram")

        print("   📊 Cancellation Result:")
        print(f"      Success: {result.get('success', False)}")
        print(f"      Message: {result.get('message', 'N/A')}")
        print(f"      Error: {result.get('error', 'N/A')}")

        if result.get("portal_url"):
            print(f"      ✅ Portal URL: {result['portal_url']}")

    except Exception as e:
        print(f"   ❌ Cancellation method error: {e}")
        import traceback
        traceback.print_exc()

    # Step 3: Test customer portal API directly
    print("\n3. Testing customer portal API directly...")
    if user and user.get('polar_customer_id'):
        try:
            import requests

            api_base = "https://sandbox-api.polar.sh/v1"
            token = os.getenv("POLAR_ACCESS_TOKEN")

            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }

            payload = {
                "customer_id": user['polar_customer_id'],
                "return_url": "https://t.me/your_bot_username"
            }

            response = requests.post(
                f"{api_base}/customer-portal",
                headers=headers,
                json=payload
            )

            print(f"   🌐 API Response Status: {response.status_code}")
            if response.status_code == 200:
                portal_data = response.json()
                print(f"   ✅ Portal URL: {portal_data.get('url', 'N/A')}")
            else:
                print(f"   ❌ API Error: {response.text}")

        except Exception as e:
            print(f"   ❌ Direct API test error: {e}")
    else:
        print("   ⚠️  No customer_id available for direct API test")

def main():
    """Main entry point"""
    print("🚀 Cancellation Issue Debug Tool")
    print("Finding why cancellation is failing\n")

    asyncio.run(debug_cancellation())

    print("\n" + "=" * 70)
    print("🎯 POSSIBLE SOLUTIONS")
    print("=" * 70)

    print("1. 🔍 Check if user has active subscription in database")
    print("2. 🔍 Verify polar_customer_id exists in user record")
    print("3. 🔍 Ensure POLAR_ACCESS_TOKEN is valid for sandbox")
    print("4. 🔍 Check if customer portal API is enabled in Polar.sh dashboard")
    print("5. 🔍 Verify customer exists in Polar.sh sandbox")

    print("\n🔧 QUICK FIXES:")
    print("- Test with a user who has completed a payment")
    print("- Check Polar.sh sandbox dashboard for customer data")
    print("- Verify API credentials are for sandbox environment")

if __name__ == "__main__":
    main()
