#!/usr/bin/env python3
"""
Production Payment Flow Test Script

This script tests the complete payment flow in production mode,
simulating real user interactions without actual payments.
"""

import os
import sys
import asyncio
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import after loading environment
from payment_handler import payment_handler
from database import db

async def test_payment_link_generation():
    """Test payment link generation in production"""
    print("💳 Testing Payment Link Generation...")

    test_user = "test_user_production_123"

    # Test monthly plan
    monthly_result = payment_handler.create_payment_link(
        user_identifier=test_user,
        plan_type="monthly",
        platform="telegram"
    )

    print(f"   📅 Monthly Plan: {'✅ SUCCESS' if monthly_result['success'] else '❌ FAILED'}")
    if monthly_result['success']:
        print(f"   🔗 Payment Link: {monthly_result['payment_link'][:50]}...")
        print(f"   💰 Amount: ${monthly_result['amount']}")
        print(f"   🏷️  Plan: {monthly_result['plan_type']}")
    else:
        print(f"   ❌ Error: {monthly_result['error']}")

    # Test annual plan
    annual_result = payment_handler.create_payment_link(
        user_identifier=test_user,
        plan_type="annual",
        platform="telegram"
    )

    print(f"   📅 Annual Plan: {'✅ SUCCESS' if annual_result['success'] else '❌ FAILED'}")
    if annual_result['success']:
        print(f"   🔗 Payment Link: {annual_result['payment_link'][:50]}...")
        print(f"   💰 Amount: ${annual_result['amount']}")
        print(f"   🏷️  Plan: {annual_result['plan_type']}")
    else:
        print(f"   ❌ Error: {annual_result['error']}")

    return monthly_result['success'] and annual_result['success']

async def test_webhook_signature_verification():
    """Test webhook signature verification"""
    print("\n🔐 Testing Webhook Signature Verification...")

    # Create a test payload
    test_payload = {
        "type": "order.paid",
        "data": {
            "id": "test_order_123",
            "customer_id": "test_customer_123",
            "amount": 2000,
            "currency": "USD"
        }
    }

    payload_str = json.dumps(test_payload, separators=(',', ':'))

    # Generate a proper signature for testing
    import hmac
    import hashlib
    expected_signature = hmac.new(
        payment_handler.webhook_secret.encode(),
        payload_str.encode(),
        hashlib.sha256
    ).hexdigest()

    valid_signature_header = f"sha256={expected_signature}"

    # Test with valid signature
    valid_result = payment_handler.verify_webhook_signature(payload_str, valid_signature_header)
    print(f"   ✅ Valid Signature Verification: {'WORKING' if valid_result else 'BROKEN'}")

    # Test with invalid signature
    invalid_result = payment_handler.verify_webhook_signature(payload_str, "sha256=invalid_signature")
    print(f"   ✅ Invalid Signature Rejection: {'WORKING' if not invalid_result else 'BROKEN'}")

    # Test with missing signature
    missing_result = payment_handler.verify_webhook_signature(payload_str, None)
    print(f"   ✅ Missing Signature Handling: {'WORKING' if not missing_result else 'BROKEN'}")

    return valid_result and not invalid_result and not missing_result

async def test_user_subscription_management():
    """Test user subscription creation and updates"""
    print("\n👤 Testing User Subscription Management...")

    test_user = "test_user_production_456"

    # Create test user
    user = await db.create_user(test_user, "telegram")
    print(f"   👤 User Creation: {'✅ SUCCESS' if user else '❌ FAILED'}")

    if not user:
        return False

    # Simulate subscription activation
    subscription_data = {
        "subscription_status": "active",
        "subscription_plan": "monthly",
        "polar_customer_id": "test_customer_prod",
        "polar_subscription_id": "test_subscription_prod",
        "subscription_start_date": datetime.utcnow().isoformat(),
        "monthly_limit": 50,
        "daily_limit": 10,
        "subscription_end_date": (datetime.utcnow().replace(day=1).replace(month=datetime.utcnow().month + 1)).isoformat()
    }

    success = await db.update_user_subscription(test_user, subscription_data)
    print(f"   📝 Subscription Update: {'✅ SUCCESS' if success else '❌ FAILED'}")

    # Verify subscription data
    updated_user = await db.get_user_by_telegram(test_user)
    if updated_user:
        print(f"   🔍 Subscription Status: {updated_user.get('subscription_status', 'unknown')}")
        print(f"   📊 Monthly Limit: {updated_user.get('monthly_limit', 'unknown')}")
        print(f"   📅 Plan Type: {updated_user.get('subscription_plan', 'unknown')}")

    return success

async def test_webhook_processing():
    """Test webhook processing with simulated data"""
    print("\n📥 Testing Webhook Processing...")

    # Simulate successful payment webhook
    test_webhook_data = {
        "type": "order.paid",
        "data": {
            "id": "test_order_prod_789",
            "customer_id": "test_customer_prod_789",
            "subscription_id": "test_subscription_prod_789",
            "amount": 2000,
            "currency": "USD",
            "metadata": {
                "user_identifier": "test_user_webhook_789",
                "plan_type": "monthly",
                "platform": "telegram",
                "telegram_id": "test_user_webhook_789"
            }
        }
    }

    result = await payment_handler.process_webhook(test_webhook_data)

    print(f"   🔄 Webhook Processing: {'✅ SUCCESS' if result['success'] else '❌ FAILED'}")
    if result['success']:
        print(f"   📝 Result: {result['message']}")
    else:
        print(f"   ❌ Error: {result['error']}")

    return result['success']

async def test_environment_isolation():
    """Test that production configuration is properly set"""
    print("\n🔒 Testing Production Configuration...")

    # Check API URL
    api_url = payment_handler.api_base_url

    print("   🌐 Environment: PRODUCTION (Production-only configuration)")
    print(f"   🔗 API URL: {api_url}")

    # Verify correct API endpoint for production
    expected_url = "https://api.polar.sh/v1"
    url_correct = api_url == expected_url
    print(f"   ✅ API URL Correct: {'YES' if url_correct else 'NO'}")

    return url_correct

async def run_comprehensive_test():
    """Run all production payment tests"""
    print("🚀 Production Payment Flow Test Suite")
    print("=" * 60)

    tests = [
        ("Environment Isolation", test_environment_isolation),
        ("Payment Link Generation", test_payment_link_generation),
        ("Webhook Signature Verification", test_webhook_signature_verification),
        ("User Subscription Management", test_user_subscription_management),
        ("Webhook Processing", test_webhook_processing)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*50}")
            print(f"Running: {test_name}")
            print('='*50)

            result = await test_func()
            results.append((test_name, result))

            status = "✅ PASS" if result else "❌ FAIL"
            print(f"\n{status}: {test_name}")

        except Exception as e:
            print(f"\n❌ CRASH: {test_name} - {str(e)}")
            results.append((test_name, False))

    # Final summary
    print(f"\n{'='*60}")
    print("📊 PRODUCTION PAYMENT FLOW TEST RESULTS")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {status} {test_name}")
        if result:
            passed += 1

    print(f"\n🎯 Overall: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All production payment tests passed!")
        print("Your payment integration is ready for production deployment.")
        print("\n📋 Ready for Production:")
        print("   ✅ Payment links generate correctly")
        print("   ✅ Webhook signatures are verified")
        print("   ✅ User subscriptions are managed properly")
        print("   ✅ Webhook processing works as expected")
        print("   ✅ Environment isolation is maintained")

        return True
    else:
        print("\n⚠️  Some tests failed. Please review the issues before deploying to production.")
        print("\n🔧 Common Issues:")
        print("   - Check POLAR_SANDBOX environment variable")
        print("   - Verify production access token is valid")
        print("   - Ensure webhook secret matches Polar.sh dashboard")
        print("   - Check product IDs are correct")
        print("   - Verify database connectivity")

        return False

def main():
    """Main function"""
    if sys.platform == 'win32':
        # Windows specific asyncio setup
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    success = asyncio.run(run_comprehensive_test())
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
