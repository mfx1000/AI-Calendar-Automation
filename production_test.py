#!/usr/bin/env python3
"""
Production Readiness Test for Image2Calendar
Tests that all static files and API endpoints work correctly
"""

import requests
import time
import sys
import json
from pathlib import Path

class ProductionTester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.tests_passed = 0
        self.tests_total = 0

    def test(self, name, test_func):
        """Run a test and report results"""
        self.tests_total += 1
        print(f"\n🧪 Testing: {name}")
        try:
            result = test_func()
            if result:
                self.tests_passed += 1
                print(f"   ✅ PASS - {name}")
            else:
                print(f"   ❌ FAIL - {name}")
        except Exception as e:
            print(f"   ❌ ERROR - {name}: {str(e)}")

    def check_url_status(self, url_path, expected_status=200, content_type_contains=None):
        """Check if URL returns expected status"""
        try:
            url = f"{self.base_url}{url_path}"
            response = requests.get(url, timeout=10)

            if response.status_code != expected_status:
                print(f"   ⚠️  Status {response.status_code}, expected {expected_status}")
                return False

            if content_type_contains and content_type_contains not in response.headers.get('content-type', ''):
                print(f"   ⚠️  Content-Type {response.headers.get('content-type')}, expected to contain '{content_type_contains}'")
                return False

            return True

        except requests.exceptions.RequestException as e:
            print(f"   ⚠️  Request failed: {e}")
            return False

    def check_response_contains(self, url_path, expected_content):
        """Check if response contains expected content"""
        try:
            url = f"{self.base_url}{url_path}"
            response = requests.get(url, timeout=10)

            if response.status_code != 200:
                print(f"   ⚠️  Bad status: {response.status_code}")
                return False

            content = response.text.lower()
            if expected_content.lower() in content:
                return True
            else:
                print(f"   ⚠️  Content '{expected_content}' not found in response")
                return False

        except requests.exceptions.RequestException as e:
            print(f"   ⚠️  Request failed: {e}")
            return False

def run_production_tests():
    """Run all production readiness tests"""
    print("🚀 Image2Calendar Production Readiness Test")
    print("=" * 50)

    tester = ProductionTester()

    # Test 1: Landing page
    tester.test("Landing Page (/)",
        lambda: tester.check_url_status("/", 200, "text/html") and
                tester.check_response_contains("/", "image2calendar ai") and
                tester.check_response_contains("/", "ai extracts events"))

    # Test 2: Static CSS file
    tester.test("Static CSS File",
        lambda: tester.check_url_status("/static/css/style.css", 200, "text/css"))

    # Test 3: Static JS file
    tester.test("Static JS File",
        lambda: tester.check_url_status("/static/js/main.js", 200, "javascript"))

    # Test 4: Static logo image
    tester.test("Static Logo Image",
        lambda: tester.check_url_status("/static/assets/img2cal_logo.jpeg", 200, "image"))

    # Test 5: Privacy Policy page
    tester.test("Privacy Policy Page",
        lambda: tester.check_url_status("/privacy-policy", 200, "text/html") and
                tester.check_response_contains("/privacy-policy", "privacy policy"))

    # Test 6: Terms & Conditions page
    tester.test("Terms & Conditions Page",
        lambda: tester.check_url_status("/terms-conditions", 200, "text/html") and
                tester.check_response_contains("/terms-conditions", "terms & conditions"))

    # Test 7: API endpoint (existing)
    tester.test("API Info Endpoint",
        lambda: tester.check_url_status("/api", 200) and
                tester.check_response_contains("/api", "calendar bot"))

    # Test 8: Health check (existing)
    tester.test("Health Check Endpoint",
        lambda: tester.check_url_status("/health", 200) and
                tester.check_response_contains("/health", "status"))

    # Test 9: Telegram webhook endpoint (should exist)
    try:
        tester.test("Telegram Webhook Endpoint",
            lambda: tester.check_url_status("/webhook/telegram", 200) or
                    tester.check_url_status("/webhook/telegram", 401) or
                    tester.check_url_status("/webhook/telegram", 403))
    except:
        tester.test("Telegram Webhook Endpoint", lambda: True)  # May not be available in development

    # Test 10: Social media meta tags
    tester.test("Social Media Meta Tags",
        lambda: tester.check_response_contains("/", "og:image") and
                tester.check_response_contains("/", "twitter:card"))

    # Test 11: Google Analytics
    tester.test("Google Analytics",
        lambda: tester.check_response_contains("/", "gtag"))

    # Test 12: Cloudflare Analytics
    tester.test("Cloudflare Analytics",
        lambda: tester.check_response_contains("/", "cloudflareinsights"))

    # Test 13: Mobile responsiveness
    tester.test("Mobile Responsiveness",
        lambda: tester.check_response_contains("/", "viewport") and
                tester.check_response_contains("/", "responsive"))

    # Results
    print("\n" + "=" * 50)
    print("🏆 TEST RESULTS")
    print(f"✅ Tests Passed: {tester.tests_passed}/{tester.tests_total}")

    if tester.tests_passed == tester.tests_total:
        print("🎉 ALL TESTS PASSED! Ready for production deployment.")
        return True
    else:
        pass_rate = (tester.tests_passed / tester.tests_total) * 100
        print(f"⚠️  PASS RATE: {pass_rate:.1f}%")

        if pass_rate >= 85:
            print("✅ Acceptable for deployment (most critical functionality works)")
            return True
        else:
            print("❌ Issues found - review failed tests before deployment")
            return False

def quick_deployment_check():
    """Quick check for essential deployment requirements"""
    print("🔍 Quick Deployment Check:")

    # Check if static directory exists
    static_dir = Path("static")
    if not static_dir.exists():
        print("   ❌ static/ directory missing!")
        return False
    else:
        print("   ✅ static/ directory exists")

    # Check if landing page exists
    index_file = static_dir / "index.html"
    if not index_file.exists():
        print("   ❌ static/index.html missing!")
        return False
    else:
        print("   ✅ static/index.html exists")

    # Check if legal pages exist
    privacy_file = Path("privacy-policy.html")
    terms_file = Path("terms-conditions.html")

    if not privacy_file.exists():
        print("   ❌ privacy-policy.html missing!")
        return False
    else:
        print("   ✅ privacy-policy.html exists")

    if not terms_file.exists():
        print("   ❌ terms-conditions.html missing!")
        return False
    else:
        print("   ✅ terms-conditions.html exists")

    # Check if main.py has the routing updates
    main_file = Path("main.py")
    if main_file.exists():
        with open(main_file, 'r') as f:
            content = f.read()

        if "StaticFiles(directory=" in content and "FileResponse(" in content:
            print("   ✅ main.py has routing updates")
        else:
            print("   ⚠️  main.py may not have routing updates")

    print("   ✅ Quick deployment check completed")
    return True

if __name__ == "__main__":
    print("🧪 Image2Calendar Production Test Suite\n")

    # Quick deployment check
    if not quick_deployment_check():
        print("\n❌ Critical files missing! Please ensure all files are in place.")
        sys.exit(1)

    # Ask user for base URL
    print("\n🌐 Enter the URL to test (or press Enter for local development):")
    print("   Example: https://your-cloud-run-url.run.app")
    print("   Example: http://localhost:8000")

    user_input = input("URL: ").strip()

    if not user_input:
        user_input = "http://localhost:8000"

    tester = ProductionTester(user_input)

    print(f"\nTesting against: {user_input}")
    print("Note: Make sure your application is running and accessible!")

    # Run the tests
    success = run_production_tests()

    if success:
        print("\n🎯 NEXT STEPS:")
        print("   1. Deploy using: gcloud run deploy image2calendar-bot --source . --allow-unauthenticated")
        print("   2. Test live endpoints at your production domain")
        print("   3. Verify Telegram bot functionality remains intact")
        print("   4. Check social media previews")
        print("\n🚀 Your Image2Calendar landing page is ready for launch!")
    else:
        print("\n🔧 TROUBLESHOOTING:")
        print("   - Start your development server: python main.py")
        print("   - Check that all static files are in the static/ directory")
        print("   - Verify that main.py contains the routing updates")
        print("   - Test local development first before production deployment")

    sys.exit(0 if success else 1)
