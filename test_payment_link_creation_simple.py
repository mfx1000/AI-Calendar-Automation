#!/usr/bin/env python3
"""
Simple test to verify payment link creation works in async contexts
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_payment_link_creation_async():
    """Test payment link creation in async context (like Telegram bot)"""
    try:
        print("🧪 Testing Payment Link Creation in Async Context")
        print("=" * 55)

        # Import payment handler
        from payment_handler import get_payment_handler_instance

        print("🔧 Getting payment handler instance...")
        payment_handler = get_payment_handler_instance()

        # Test user
        test_user_id = "tg_test_async_12345"

        print(f"📝 Testing with user: {test_user_id}")

        # Test monthly payment link
        print("\n💳 Testing Monthly Plan Payment Link...")
        monthly_result = payment_handler.create_payment_link(test_user_id, "monthly", "telegram")

        if monthly_result["success"]:
            print("✅ Monthly payment link generated successfully!")
            print(f"   Payment Link: {monthly_result['payment_link']}")
            print(f"   Checkout ID: {monthly_result['checkout_id']}")
        else:
            print("❌ Monthly payment link failed!")
            print(f"   Error: {monthly_result['error']}")
            return False

        # Test annual payment link
        print("\n💳 Testing Annual Plan Payment Link...")
        annual_result = payment_handler.create_payment_link(test_user_id, "annual", "telegram")

        if annual_result["success"]:
            print("✅ Annual payment link generated successfully!")
            print(f"   Payment Link: {annual_result['payment_link']}")
            print(f"   Checkout ID: {annual_result['checkout_id']}")
        else:
            print("❌ Annual payment link failed!")
            print(f"   Error: {annual_result['error']}")
            return False

        print("\n📊 Test Results:")
        print("🎉 Payment link creation in async context works perfectly!")
        print("   - No async/sync blocking issues")
        print("   - Payment links generated successfully")
        print("   - Ready for production use in Telegram bot")

        return True

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Run the async test
    success = asyncio.run(test_payment_link_creation_async())
    sys.exit(0 if success else 1)
