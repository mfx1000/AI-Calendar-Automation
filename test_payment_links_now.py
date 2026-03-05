#!/usr/bin/env python3
"""
Test script to verify payment link generation with correct Polar.sh product IDs
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_payment_link_generation():
    """Test payment link generation with current environment variables"""
    try:
        # Import payment handler
        from payment_handler import get_payment_handler_instance

        # Get payment handler instance
        payment_handler = get_payment_handler_instance()

        # Test data
        test_user_id = "tg_test_12345"

        print("🔧 Testing Payment Link Generation")
        print("=" * 50)

        # Check environment variables
        monthly_id = os.getenv("POLAR_MONTHLY_PRODUCT_ID")
        annual_id = os.getenv("POLAR_ANNUAL_PRODUCT_ID")

        print(f"📋 Environment Variables:")
        print(f"   POLAR_MONTHLY_PRODUCT_ID: {monthly_id}")
        print(f"   POLAR_ANNUAL_PRODUCT_ID: {annual_id}")
        print()

        # Test monthly payment link
        print("💳 Testing Monthly Plan Payment Link...")
        monthly_result = payment_handler.create_payment_link(test_user_id, "monthly", "telegram")

        if monthly_result["success"]:
            print("✅ Monthly payment link generated successfully!")
            print(f"   Payment Link: {monthly_result['payment_link']}")
            print(f"   Checkout ID: {monthly_result['checkout_id']}")
        else:
            print("❌ Monthly payment link failed!")
            print(f"   Error: {monthly_result['error']}")

        print()

        # Test annual payment link
        print("💳 Testing Annual Plan Payment Link...")
        annual_result = payment_handler.create_payment_link(test_user_id, "annual", "telegram")

        if annual_result["success"]:
            print("✅ Annual payment link generated successfully!")
            print(f"   Payment Link: {annual_result['payment_link']}")
            print(f"   Checkout ID: {annual_result['checkout_id']}")
        else:
            print("❌ Annual payment link failed!")
            print(f"   Error: {annual_result['error']}")

        print()

        # Summary
        print("📊 Test Results:")
        monthly_success = monthly_result["success"]
        annual_success = annual_result["success"]

        if monthly_success and annual_success:
            print("🎉 ALL TESTS PASSED! Payment links are working correctly.")
            return True
        else:
            print("⚠️  SOME TESTS FAILED!")
            print(f"   Monthly: {'✅ PASS' if monthly_success else '❌ FAIL'}")
            print(f"   Annual: {'✅ PASS' if annual_success else '❌ FAIL'}")
            return False

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        return False

if __name__ == "__main__":
    success = test_payment_link_generation()
    sys.exit(0 if success else 1)
