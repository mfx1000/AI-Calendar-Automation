#!/usr/bin/env python3
"""
Test Production API Connectivity for Polar.sh Migration

This script tests the production API connectivity and configuration
to ensure the migration from sandbox to production is working correctly.
"""

import os
import sys
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_environment_variables():
    """Test that all required environment variables are set"""
    print("🔍 Testing Environment Variables...")

    required_vars = [
        "POLAR_ACCESS_TOKEN",
        "POLAR_WEBHOOK_SECRET",
        "POLAR_WEBHOOK_URL",
        "POLAR_MONTHLY_PRODUCT_ID",
        "POLAR_ANNUAL_PRODUCT_ID"
    ]

    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing_vars.append(var)
        else:
            # Mask sensitive information
            if "TOKEN" in var or "SECRET" in var:
                display_value = value[:10] + "..." if len(value) > 10 else "SET"
            else:
                display_value = value
            print(f"   ✅ {var}: {display_value}")

    if missing_vars:
        print(f"   ❌ Missing variables: {', '.join(missing_vars)}")
        return False

    print("   🔧 Environment: PRODUCTION (Production-only configuration)")

    return True

def test_api_connectivity():
    """Test API connectivity to Polar.sh"""
    print("\n🌐 Testing API Connectivity...")

    access_token = os.getenv("POLAR_ACCESS_TOKEN")
    api_base_url = "https://api.polar.sh/v1"  # Production API

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    try:
        # Test basic API connectivity
        response = requests.get(f"{api_base_url}/products", headers=headers, timeout=10)

        if response.status_code == 200:
            products = response.json()
            print(f"   ✅ API Connection: SUCCESS")
            print(f"   📊 Products found: {len(products.get('items', []))}")

            # Check if our product IDs exist
            monthly_id = os.getenv("POLAR_MONTHLY_PRODUCT_ID")
            annual_id = os.getenv("POLAR_ANNUAL_PRODUCT_ID")

            product_ids = [p['id'] for p in products.get('items', [])]
            monthly_exists = monthly_id in product_ids
            annual_exists = annual_id in product_ids

            print(f"   📦 Monthly Product ({monthly_id}): {'✅ FOUND' if monthly_exists else '❌ NOT FOUND'}")
            print(f"   📦 Annual Product ({annual_id}): {'✅ FOUND' if annual_exists else '❌ NOT FOUND'}")

            if not monthly_exists or not annual_exists:
                print("   ⚠️  Some products not found - please verify product IDs in Polar.sh dashboard")
                return False

            return True
        else:
            print(f"   ❌ API Connection: FAILED (Status: {response.status_code})")
            print(f"   Error: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"   ❌ API Connection: ERROR - {str(e)}")
        return False

def test_webhook_url():
    """Test webhook URL configuration"""
    print("\n🔗 Testing Webhook Configuration...")

    webhook_url = os.getenv("POLAR_WEBHOOK_URL")

    print(f"   📡 Webhook URL: {webhook_url}")
    print("   🔧 Environment: PRODUCTION (Production-only configuration)")

    # Check if webhook URL points to production domain
    if "image2calendar.com" in webhook_url and webhook_url.startswith("https://"):
        print("   ✅ Webhook URL configuration looks correct")
    else:
        print("   ⚠️  Webhook URL should point to production domain with HTTPS")

    # Test webhook endpoint accessibility (basic connectivity test)
    try:
        response = requests.get(webhook_url, timeout=5)
        if response.status_code in [200, 405]:  # 405 is OK for GET on POST endpoint
            print("   ✅ Webhook endpoint is accessible")
            return True
        else:
            print(f"   ⚠️  Webhook endpoint returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Webhook endpoint not accessible: {str(e)}")
        return False

def test_payment_handler_initialization():
    """Test payment handler initialization"""
    print("\n💳 Testing Payment Handler Initialization...")

    try:
        # Import the payment handler (this will initialize it)
        from payment_handler import payment_handler

        print(f"   ✅ Payment handler initialized successfully")
        print("   🔧 Environment: PRODUCTION (Production-only configuration)")
        print(f"   🌐 API Base URL: {payment_handler.api_base_url}")

        return True

    except Exception as e:
        print(f"   ❌ Payment handler initialization failed: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Polar.sh Production Migration Test Suite")
    print("=" * 50)

    tests = [
        ("Environment Variables", test_environment_variables),
        ("API Connectivity", test_api_connectivity),
        ("Webhook Configuration", test_webhook_url),
        ("Payment Handler", test_payment_handler_initialization)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"   ❌ {test_name}: CRASHED - {str(e)}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {status} {test_name}")
        if result:
            passed += 1

    print(f"\n🎯 Overall: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Your production migration configuration looks good.")
        print("\n📋 Next Steps:")
        print("   1. Update your Polar.sh dashboard webhook URL to: https://image2calendar.com/webhooks/polar")
        print("   2. Test payment flow with a small transaction")
        print("   3. Monitor webhook logs for successful processing")
        print("   4. Deploy to production environment")
        return True
    else:
        print("⚠️  Some tests failed. Please address the issues before deploying to production.")
        print("\n🔧 Common Issues:")
        print("   - Verify POLAR_ACCESS_TOKEN is correct for production")
        print("   - Check product IDs match your Polar.sh dashboard")
        print("   - Ensure webhook URL is accessible and HTTPS")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
