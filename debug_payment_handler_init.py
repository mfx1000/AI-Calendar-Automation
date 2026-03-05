#!/usr/bin/env python3
"""
Debug script to test payment handler initialization and link creation
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_payment_handler_initialization():
    """Test payment handler initialization like the bot does it"""
    try:
        print("🔧 Testing Payment Handler Initialization")
        print("=" * 50)

        # Import and initialize payment handler like the bot does
        from payment_handler import get_payment_handler_instance

        print("📦 Getting payment handler instance...")
        payment_handler = get_payment_handler_instance()

        print(f"✅ Payment handler instance: {payment_handler}")
        print(f"   Access token set: {bool(payment_handler.access_token)}")
        print(f"   Webhook secret set: {bool(payment_handler.webhook_secret)}")
        print(f"   API base URL: {payment_handler.api_base_url}")

        # Test creating payment links
        test_user_id = "tg_debug_12345"

        print(f"\n💳 Testing payment link creation for user: {test_user_id}")

        # Test monthly
        print("\n📄 Creating monthly payment link...")
        monthly_result = payment_handler.create_payment_link(test_user_id, "monthly", "telegram")
        print(f"   Result: {monthly_result}")

        # Test annual
        print("\n📄 Creating annual payment link...")
        annual_result = payment_handler.create_payment_link(test_user_id, "annual", "telegram")
        print(f"   Result: {annual_result}")

        # Check results
        monthly_success = monthly_result.get("success", False)
        annual_success = annual_result.get("success", False)

        print(f"\n📊 Results:")
        print(f"   Monthly: {'✅ SUCCESS' if monthly_success else '❌ FAILED'}")
        print(f"   Annual: {'✅ SUCCESS' if annual_success else '❌ FAILED'}")

        if monthly_success and annual_success:
            print("🎉 All payment links created successfully!")
            return True
        else:
            print("❌ Some payment links failed!")
            if not monthly_success:
                print(f"   Monthly error: {monthly_result.get('error', 'Unknown error')}")
            if not annual_success:
                print(f"   Annual error: {annual_result.get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"❌ Exception during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_payment_handler_initialization()
    sys.exit(0 if success else 1)
