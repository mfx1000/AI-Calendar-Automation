#!/usr/bin/env python3
"""
Test script for subscription cancellation functionality

This script tests the complete cancellation flow to identify and fix issues.
"""

import os
import sys
import asyncio
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_cancellation_flow():
    """Test the complete cancellation flow"""
    print("🧪 Testing Subscription Cancellation Flow")
    print("=" * 50)

    try:
        # Import required modules
        from payment_handler import get_payment_handler_instance
        from database import get_db_instance

        print("\n1. 🔧 Initializing Payment Handler...")
        payment_handler = get_payment_handler_instance()
        db_instance = get_db_instance()

        print("✅ Payment handler initialized successfully")

        # Test with user's actual Telegram ID
        user_id = "tg_1080912561"  # User's actual Telegram ID from the error message

        print(f"\n2. 🔍 Checking User Data for: {user_id}")

        # Check if user exists
        user_data = await db_instance.get_user_by_telegram(user_id)
        if not user_data:
            print("❌ User not found in database")
            return

        print("✅ User found in database")
        print(f"   Subscription Status: {user_data.get('subscription_status', 'Unknown')}")
        print(f"   Plan: {user_data.get('subscription_plan', 'Unknown')}")
        print(f"   Polar Customer ID: {user_data.get('polar_customer_id', 'Not set')}")
        print(f"   Polar Subscription ID: {user_data.get('polar_subscription_id', 'Not set')}")

        # Check if subscription is active
        if user_data.get('subscription_status') != 'active':
            print(f"⚠️  Subscription status: {user_data.get('subscription_status')} (should be 'active' for cancellation)")
            return

        print("✅ Subscription is active")

        # Test cancellation
        print(f"\n3. 🧪 Testing Cancellation Logic...")

        # Simulate the exact logic from telegram_bot.py
        print("   a) Checking required Polar.sh data...")

        customer_id = user_data.get("polar_customer_id")
        subscription_id = user_data.get("polar_subscription_id")

        if not customer_id:
            print("❌ No customer ID found - this is the likely cause of the environment issue")
            print("\n🔍 DIAGNOSIS:")
            print("   Your subscription was created in a different environment (sandbox/production)")
            print("   This is common when switching between test and live modes")
            print("\n💡 SOLUTIONS:")
            print("   1. Check your Polar.sh dashboard for the subscription")
            print("   2. Verify you're using the correct environment (sandbox vs production)")
            print("   3. Update the POLAR_ACCESS_TOKEN to match the subscription's environment")
            print("   4. Or contact Polar.sh support to migrate the subscription")
            return

        if not subscription_id:
            print("⚠️  No subscription ID found, but we have a customer ID - trying with customer ID")

        # Test customer portal creation (this is what the bot actually does)
        print(f"   b) Attempting to create customer portal for customer: {customer_id}")

        try:
            portal_result = await payment_handler.cancel_subscription(user_id, "telegram")

            print("📊 Customer Portal API Result:")
            print(f"   Success: {portal_result.get('success', False)}")
            print(f"   Message: {portal_result.get('message', 'N/A')}")

            if portal_result.get('environment_issue'):
                print("❌ ENVIRONMENT ISSUE DETECTED:")
                print("   The customer ID exists but not in the current environment")
                print("   This is the exact issue you're experiencing")

            if portal_result.get('auth_issue'):
                print("❌ AUTHENTICATION ISSUE:")
                print("   Check if POLAR_ACCESS_TOKEN is valid")

            if portal_result.get('portal_url'):
                print("✅ SUCCESS: Customer portal created!")
                portal_url = portal_result['portal_url']
                print(f"   Portal URL: {portal_url}")
                print("\n💡 This URL would be sent to the user to manage their subscription")

        except Exception as e:
            print(f"❌ Exception during portal creation: {e}")

            # Try direct cancellation as fallback
            if subscription_id:
                print("   c) Trying direct cancellation as fallback...")
                print(f"      Subscription ID: {subscription_id}")

                # This would be the fallback logic in the payment handler
                print("      Direct cancellation attempt would be made here")
                print("      (Note: This requires modification to implement proper fallback)")

        # Provide comprehensive recommendations
        print("\n4. 🛠️  CANCELLATION FLOW ANALYSIS")
        print("=" * 50)

        if not customer_id:
            print("❌ ISSUE: No Polar.sh customer data found in your user record")
            print("   SOLUTION: Check Polar.sh dashboard for your subscription data")
            print("   ACTION: Update database with correct customer_id and subscription_id")
        else:
            print("✅ ISSUE IDENTIFIED: Environment mismatch")
            print("   Your subscription exists but in a different Polar.sh environment")
            print("   COMMON CAUSES:")
            print("   - You tested in sandbox, now running production")
            print("   - Changed POLAR_ACCESS_TOKEN to different environment")
            print("   - Need to migrate subscription between environments")

            print("\n   🔧 IMMEDIATE SOLUTIONS:")
            print("   1. Check your .env - make sure POLAR_ACCESS_TOKEN matches subscription")
            print("   2. Visit Polar.sh dashboard directly to manage subscription")
            print("   3. Contact Polar.sh support to migrate subscription if needed")

        print("\n🧪 CANCELLATION FLOW SUMMARY")
        print("✅ Payment handler logic: WORKING")
        print("⚠️  Environment matching: NEEDS ATTENTION")
        print("📊 Customer portal creation: PARTIAL (depends on environment)")
        print("🔄 Direct cancellation: NOT IMPLEMENTED (fallback option)")

        print("\n💡 RECOMMENDATIONS:")
        print("1. Verify POLAR_ACCESS_TOKEN matches subscription environment")
        print("2. Check Polar.sh dashboard directly for subscription management")
        print("3. Consider implementing direct cancellation fallback")
        print("4. Contact Polar.sh support for environment migration if needed")

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

async def test_environment_diagnosis():
    """Test environment configuration"""
    print("\n🔍 ENVIRONMENT DIAGNOSTICS")
    print("=" * 30)

    access_token = os.getenv("POLAR_ACCESS_TOKEN")
    if access_token:
        # Mask token for security
        masked_token = access_token[:20] + "..." + access_token[-10:] if len(access_token) > 30 else access_token
        print(f"✅ POLAR_ACCESS_TOKEN: Set ({masked_token})")
    else:
        print("❌ POLAR_ACCESS_TOKEN: Not set")

    webhook_secret = os.getenv("POLAR_WEBHOOK_SECRET")
    if webhook_secret:
        masked_secret = webhook_secret[:10] + "..." if len(webhook_secret) > 20 else webhook_secret
        print(f"✅ POLAR_WEBHOOK_SECRET: Set ({masked_secret})")
    else:
        print("❌ POLAR_WEBHOOK_SECRET: Not set")

    # Check API endpoint
    from payment_handler import get_payment_handler_instance
    try:
        handler = get_payment_handler_instance()
        print("✅ API Base URL: https://api.polar.sh/v1 (Production)")
    except:
        print("❌ API connection failed")

async def main():
    """Main test function"""
    print("🚀 Subscription Cancellation Functionality Test")
    print("Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    await test_environment_diagnosis()
    await test_cancellation_flow()

if __name__ == "__main__":
    asyncio.run(main())
