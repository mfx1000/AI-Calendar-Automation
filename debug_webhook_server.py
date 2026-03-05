#!/usr/bin/env python3
"""
Webhook Server Debug Script

This script helps debug webhook server issues and provides
comprehensive diagnostics for Polar.sh webhook integration.
"""

import os
import json
import requests
from dotenv import load_dotenv
import sys

# Load environment variables
load_dotenv()

def debug_server_configuration():
    """Debug server and webhook configuration"""
    print("🔍 Server Configuration Debug")
    print("=" * 50)

    # Check environment variables
    webhook_url = os.getenv("POLAR_WEBHOOK_URL")
    access_token = os.getenv("POLAR_ACCESS_TOKEN")
    server_host = os.getenv("HOST", "0.0.0.0")
    server_port = os.getenv("PORT", "8000")

    print(f"Webhook URL: {webhook_url or 'Not set'}")
    print(f"Access Token: {access_token[:20]}...{' (set)' if access_token else ' (not set)'}")
    print(f"Server Host: {server_host}")
    print(f"Server Port: {server_port}")

    issues = []

    if not webhook_url:
        issues.append("POLAR_WEBHOOK_URL not set")
    elif not webhook_url.startswith("https://"):
        issues.append("POLAR_WEBHOOK_URL should be HTTPS for production")

    if not access_token:
        issues.append("POLAR_ACCESS_TOKEN not set")

    return issues

def test_webhook_endpoint():
    """Test if webhook endpoint is accessible"""
    print("\n🌐 Webhook Endpoint Test")
    print("=" * 50)

    webhook_url = os.getenv("POLAR_WEBHOOK_URL")

    if not webhook_url:
        print("❌ POLAR_WEBHOOK_URL not configured")
        return False

    try:
        # Test GET request (Polar.sh webhook verification)
        response = requests.get(f"{webhook_url}/webhooks/polar", timeout=10)

        if response.status_code == 200:
            print("✅ Webhook GET endpoint accessible")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Webhook GET endpoint failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to webhook server")
        print("   Make sure the server is running on the correct host/port")
        return False
    except Exception as e:
        print(f"❌ Webhook test error: {e}")
        return False

def test_polar_webhook_format():
    """Test webhook payload format that Polar.sh sends"""
    print("\n📥 Polar.sh Webhook Format Test")
    print("=" * 50)

    # Sample webhook payload that Polar.sh sends
    sample_webhook = {
        "type": "order.paid",
        "data": {
            "id": "evt_test_webhook",
            "created_at": "2025-01-29T03:48:00Z",
            "modified_at": "2025-01-29T03:48:00Z",
            "type": "order",
            "action": "paid",
            "data": {
                "id": "ord_test_123",
                "amount": 2000,
                "currency": "USD",
                "customer_id": "cus_test_123",
                "subscription_id": "sub_test_123",
                "metadata": {
                    "user_identifier": "tg_123456789",
                    "plan_type": "monthly",
                    "platform": "telegram"
                }
            }
        }
    }

    webhook_url = os.getenv("POLAR_WEBHOOK_URL")
    access_token = os.getenv("POLAR_ACCESS_TOKEN")

    if not webhook_url or not access_token:
        print("❌ Missing webhook URL or access token")
        return False

    # Generate signature (simplified for testing)
    import hmac
    import hashlib

    payload_str = json.dumps(sample_webhook, separators=(',', ':'))
    secret = os.getenv("POLAR_WEBHOOK_SECRET", "")

    if not secret:
        print("⚠️  POLAR_WEBHOOK_SECRET not set - signature verification will fail")
        print("   This is expected in sandbox mode for testing")

    signature = hmac.new(
        secret.encode(),
        payload_str.encode(),
        hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "Polar-Signature-256": f"sha256={signature}"
    }

    try:
        response = requests.post(
            f"{webhook_url}/webhooks/polar",
            json=sample_webhook,
            headers=headers,
            timeout=10
        )

        print(f"Webhook test response: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ Webhook processed successfully")
            print(f"   Result: {result}")
            return True
        else:
            print(f"❌ Webhook failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Webhook request error: {e}")
        return False

def check_polar_dashboard_webhook():
    """Check if webhook is properly configured in Polar.sh dashboard"""
    print("\n📊 Polar.sh Dashboard Webhook Check")
    print("=" * 50)

    print("Manual verification needed:")
    print("1. Go to Polar.sh Dashboard → Settings → Webhooks")
    print("2. Check if webhook URL is set to:", os.getenv("POLAR_WEBHOOK_URL"))
    print("3. Ensure webhook is enabled and active")
    print("4. Check webhook delivery logs for any failed attempts")

    # Check if we're using sandbox or production
    access_token = os.getenv("POLAR_ACCESS_TOKEN", "")
    if "sandbox" in access_token.lower():
        print("\n✅ Using SANDBOX mode")
        print("   Dashboard URL: https://sandbox.polar.sh/dashboard")
    else:
        print("\n⚠️  Using PRODUCTION mode")
        print("   Dashboard URL: https://polar.sh/dashboard")

def test_payment_link_creation():
    """Test payment link creation to ensure API works"""
    print("\n🛒 Payment Link Creation Test")
    print("=" * 50)

    try:
        # Import payment handler (this will fail if database isn't available)
        from payment_handler import payment_handler

        print("✅ Payment handler imported")

        # Test link creation
        result = payment_handler.create_payment_link("tg_test_user", "monthly", "telegram")

        if result["success"]:
            print("✅ Payment link created successfully")
            print(f"   Link: {result['payment_link']}")
            print(f"   Is Sandbox: {'sandbox.polar.sh' in result['payment_link']}")
            return True
        else:
            print(f"❌ Payment link creation failed: {result['error']}")
            return False

    except Exception as e:
        print(f"❌ Payment handler error: {e}")
        print("   This might be due to missing database or environment variables")
        return False

def generate_troubleshooting_guide():
    """Generate comprehensive troubleshooting guide"""
    print("\n🔧 TROUBLESHOOTING GUIDE")
    print("=" * 70)

    print("\n1. SERVER ERRORS AFTER SANDBOX SWITCH:")
    print("   • Clear Python cache: find . -name '__pycache__' -exec rm -rf {} +")
    print("   • Restart server completely")
    print("   • Check server logs for specific error messages")

    print("\n2. WEBHOOK CONFIGURATION:")
    print("   • Update Polar.sh dashboard webhook URL to match POLAR_WEBHOOK_URL")
    print("   • Use sandbox dashboard if using sandbox token")
    print("   • Enable webhook and test delivery")

    print("\n3. ENVIRONMENT VARIABLES:")
    print("   • POLAR_WEBHOOK_URL should be your ngrok/tunnel URL + /webhooks/polar")
    print("   • POLAR_WEBHOOK_SECRET should match dashboard setting")
    print("   • POLAR_ACCESS_TOKEN should be sandbox token for testing")

    print("\n4. COMMON ISSUES:")
    print("   • HTTPS required for production webhooks")
    print("   • Webhook signature verification might fail in sandbox")
    print("   • Database connectivity issues after mode switch")

    print("\n5. TESTING STEPS:")
    print("   1. Start server: python telegram_server.py")
    print("   2. Test webhook: curl http://localhost:8000/webhooks/polar")
    print("   3. Test payment: python test_payment_links_now.py")
    print("   4. Check Polar.sh dashboard webhook logs")

def main():
    """Main debug function"""
    print("🚀 Webhook Server Debug Tool")
    print("Diagnosing Polar.sh webhook integration issues\n")

    # Run all diagnostics
    config_issues = debug_server_configuration()
    endpoint_ok = test_webhook_endpoint()
    webhook_ok = test_polar_webhook_format()
    payment_ok = test_payment_link_creation()

    # Summary
    print("\n" + "=" * 70)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 70)

    all_good = len(config_issues) == 0 and endpoint_ok and webhook_ok and payment_ok

    if all_good:
        print("🎉 All systems operational!")
        print("   Webhook integration should be working correctly.")
    else:
        print("❌ Issues found:")
        for issue in config_issues:
            print(f"   • {issue}")
        if not endpoint_ok:
            print("   • Webhook endpoint not accessible")
        if not webhook_ok:
            print("   • Webhook processing failed")
        if not payment_ok:
            print("   • Payment link creation failed")

    check_polar_dashboard_webhook()
    generate_troubleshooting_guide()

    print(f"\n🔧 QUICK FIXES:")
    print("- Update webhook URL in Polar.sh dashboard")
    print("- Restart server and clear cache")
    print("- Verify environment variables")
    print("- Test with sandbox mode first")

if __name__ == "__main__":
    main()
