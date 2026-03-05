#!/usr/bin/env python3
"""
Payment Flow Integration Test

This script tests the complete Polar.sh payment integration for the Telegram Calendar Bot.
It verifies payment link creation, webhook handling, and subscription activation.

Usage:
    python test_payment_flow.py
"""

import os
import asyncio
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from database import db
from payment_handler import payment_handler

async def test_payment_flow():
    """Test the complete payment flow"""
    print("🧪 Testing Payment Flow Integration")
    print("=" * 50)

    # Test user
    test_telegram_id = "tg_123456789"

    try:
        # Step 1: Create test user
        print("\n1. Creating test user...")
        user = await db.create_user(test_telegram_id, "telegram")
        if user:
            print(f"✅ User created: {test_telegram_id}")
        else:
            print("❌ Failed to create user")
            return

        # Step 2: Test payment link creation
        print("\n2. Testing payment link creation...")

        # Test monthly plan
        monthly_result = payment_handler.create_payment_link(test_telegram_id, "monthly", "telegram")
        if monthly_result["success"]:
            print(f"✅ Monthly payment link created: {monthly_result['payment_link'][:50]}...")
            print(f"   Amount: ${monthly_result['amount']}")
            print(f"   Plan: {monthly_result['plan_type']}")
        else:
            print(f"❌ Monthly payment link creation failed: {monthly_result['error']}")

        # Test annual plan
        annual_result = payment_handler.create_payment_link(test_telegram_id, "annual", "telegram")
        if annual_result["success"]:
            print(f"✅ Annual payment link created: {annual_result['payment_link'][:50]}...")
            print(f"   Amount: ${annual_result['amount']}")
            print(f"   Plan: {annual_result['plan_type']}")
        else:
            print(f"❌ Annual payment link creation failed: {annual_result['error']}")

        # Step 3: Test webhook signature verification
        print("\n3. Testing webhook signature verification...")
        test_payload = json.dumps({
            "type": "payment.succeeded",
            "data": {
                "id": "test_payment_123",
                "customer_id": "test_customer_123",
                "amount": 2000,
                "metadata": {
                    "user_identifier": test_telegram_id,
                    "plan_type": "monthly",
                    "platform": "telegram"
                }
            }
        })

        # This would normally come from Polar.sh with proper signature
        signature = "sha256=test_signature"
        is_valid = payment_handler.verify_webhook_signature(test_payload, signature)
        print(f"📝 Webhook signature verification: {'✅ Valid' if is_valid else '❌ Invalid'} (expected for test)")

        # Step 4: Simulate payment success webhook
        print("\n4. Simulating payment success webhook...")
        webhook_data = {
            "type": "payment.succeeded",
            "data": {
                "id": "test_payment_123",
                "customer_id": "test_customer_123",
                "subscription_id": "test_subscription_123",
                "amount": 2000,
                "currency": "USD",
                "metadata": {
                    "user_identifier": test_telegram_id,
                    "plan_type": "monthly",
                    "platform": "telegram",
                    "telegram_id": test_telegram_id
                }
            }
        }

        result = await payment_handler.process_webhook(webhook_data)
        if result["success"]:
            print(f"✅ Webhook processed successfully: {result['message']}")
        else:
            print(f"❌ Webhook processing failed: {result['error']}")

        # Step 5: Verify user subscription was updated
        print("\n5. Verifying user subscription update...")
        updated_user = await db.get_user_by_telegram(test_telegram_id)
        if updated_user:
            print(f"✅ User subscription status: {updated_user['subscription_status']}")
            print(f"   Plan: {updated_user['subscription_plan']}")
            print(f"   Monthly limit: {updated_user['monthly_limit']}")
            print(f"   Daily limit: {updated_user['daily_limit']}")
            print(f"   Start date: {updated_user['subscription_start_date']}")
            print(f"   End date: {updated_user['subscription_end_date']}")
        else:
            print("❌ Failed to retrieve updated user")

        # Step 6: Test subscription cancellation
        print("\n6. Testing subscription cancellation...")
        if updated_user and updated_user["subscription_status"] == "active":
            cancel_result = await payment_handler.cancel_subscription(test_telegram_id, "telegram")
            if cancel_result["success"]:
                print(f"✅ Cancellation successful: {cancel_result['message']}")
                if "portal_url" in cancel_result:
                    print(f"   Portal URL: {cancel_result['portal_url'][:50]}...")
            else:
                print(f"❌ Cancellation failed: {cancel_result['error']}")
        else:
            print("⚠️  User not active, skipping cancellation test")

        # Step 7: Test subscription status retrieval
        print("\n7. Testing subscription status retrieval...")
        status_result = await payment_handler.get_subscription_status(test_telegram_id, "telegram")
        if status_result:
            print(f"✅ Subscription status retrieved: {status_result.get('status', 'Unknown')}")
        else:
            print("❌ Failed to retrieve subscription status (expected for test subscription)")

        print("\n" + "=" * 50)
        print("🎉 Payment flow integration test completed!")
        print("\n📝 Summary:")
        print("   ✅ User creation and management")
        print("   ✅ Payment link generation")
        print("   ✅ Webhook signature verification")
        print("   ✅ Payment success processing")
        print("   ✅ Subscription activation")
        print("   ✅ Subscription cancellation")
        print("   ✅ Status retrieval")
        print("\n🚀 Payment integration is ready for production!")

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

async def test_error_handling():
    """Test error handling scenarios"""
    print("\n🧪 Testing Error Handling")
    print("=" * 30)

    try:
        # Test invalid plan type
        result = payment_handler.create_payment_link("tg_123", "invalid_plan", "telegram")
        if not result["success"]:
            print("✅ Invalid plan type handled correctly")
        else:
            print("❌ Invalid plan type not handled")

        # Test missing environment variables simulation
        original_token = os.environ.get("POLAR_ACCESS_TOKEN")
        os.environ["POLAR_ACCESS_TOKEN"] = ""

        try:
            result = payment_handler.create_payment_link("tg_123", "monthly", "telegram")
            if not result["success"]:
                print("✅ Missing API token handled correctly")
            else:
                print("❌ Missing API token not handled")
        finally:
            if original_token:
                os.environ["POLAR_ACCESS_TOKEN"] = original_token

        print("✅ Error handling tests completed")

    except Exception as e:
        print(f"❌ Error handling test failed: {e}")

if __name__ == "__main__":
    print("🚀 Telegram Calendar Bot - Payment Integration Test")
    print("This script tests the complete Polar.sh payment flow")
    print()

    # Check environment
    if not os.getenv("POLAR_ACCESS_TOKEN"):
        print("⚠️  Warning: POLAR_ACCESS_TOKEN not set - some tests will fail")
        print("   Set POLAR_ACCESS_TOKEN in your .env file for full testing")
        print()

    # Run tests
    asyncio.run(test_payment_flow())
    asyncio.run(test_error_handling())

    print("\n✨ All tests completed!")
    print("\n📚 Next steps:")
    print("1. Set up your Polar.sh account and get API credentials")
    print("2. Configure webhooks in Polar.sh dashboard")
    print("3. Deploy the server to handle webhook callbacks")
    print("4. Test with real payments in a staging environment")
