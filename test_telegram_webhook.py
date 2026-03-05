#!/usr/bin/env python3
"""
Telegram Webhook Testing Suite

Comprehensive testing for Telegram webhook functionality in production.
Tests webhook endpoints, bot responses, and system health.

Usage:
    python test_telegram_webhook.py --webhook-url https://yourdomain.com/webhook/telegram

Test Categories:
- Webhook endpoint accessibility
- Bot webhook configuration
- Message processing simulation
- Health checks
- Error scenarios
"""

import os
import sys
import json
import requests
import argparse
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class WebhookTester:
    def __init__(self, webhook_url: str, bot_token: str = None):
        self.webhook_url = webhook_url
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.test_results = []

    def log_test(self, test_name: str, success: bool, message: str, details: dict = None):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
        self.test_results.append(result)

        status = "✅" if success else "❌"
        print(f"{status} {test_name}: {message}")

        if details:
            for key, value in details.items():
                print(f"   {key}: {value}")

    def test_endpoint_accessibility(self):
        """Test webhook endpoint accessibility"""
        print("🔍 Testing webhook endpoint accessibility...")

        try:
            # Test GET request
            response = requests.get(self.webhook_url, timeout=10)

            if response.status_code == 200:
                self.log_test(
                    "Endpoint GET Access",
                    True,
                    "Webhook endpoint is accessible via GET",
                    {"status_code": response.status_code, "response": response.text[:100]}
                )
            else:
                self.log_test(
                    "Endpoint GET Access",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:100]}
                )

            # Test POST request with sample data
            sample_update = {
                "update_id": 123456789,
                "message": {
                    "message_id": 1,
                    "from": {"id": 12345, "is_bot": False, "first_name": "Test"},
                    "chat": {"id": 12345, "type": "private"},
                    "date": 1640995200,
                    "text": "/start"
                }
            }

            response = requests.post(
                self.webhook_url,
                json=sample_update,
                timeout=10,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code in [200, 201]:
                self.log_test(
                    "Endpoint POST Access",
                    True,
                    "Webhook endpoint accepts POST requests",
                    {"status_code": response.status_code, "response": response.text[:100]}
                )
            else:
                self.log_test(
                    "Endpoint POST Access",
                    False,
                    f"POST request failed: {response.status_code}",
                    {"status_code": response.status_code, "response": response.text[:100]}
                )

        except requests.exceptions.RequestException as e:
            self.log_test(
                "Endpoint Accessibility",
                False,
                f"Request failed: {str(e)}"
            )

    def test_webhook_configuration(self):
        """Test Telegram webhook configuration"""
        print("🔧 Testing webhook configuration...")

        if not self.bot_token:
            self.log_test(
                "Webhook Configuration",
                False,
                "Bot token not available"
            )
            return

        try:
            # Get webhook info
            api_url = f"https://api.telegram.org/bot{self.bot_token}/getWebhookInfo"
            response = requests.get(api_url, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    webhook_info = result.get("result", {})
                    configured_url = webhook_info.get("url", "")

                    if configured_url == self.webhook_url:
                        self.log_test(
                            "Webhook Configuration",
                            True,
                            "Webhook is correctly configured",
                            {
                                "configured_url": configured_url,
                                "has_custom_certificate": webhook_info.get("has_custom_certificate", False),
                                "pending_update_count": webhook_info.get("pending_update_count", 0),
                                "max_connections": webhook_info.get("max_connections", "Not set")
                            }
                        )
                    else:
                        self.log_test(
                            "Webhook Configuration",
                            False,
                            f"URL mismatch - Expected: {self.webhook_url}, Got: {configured_url}",
                            {"configured_url": configured_url}
                        )
                else:
                    self.log_test(
                        "Webhook Configuration",
                        False,
                        f"API error: {result.get('description', 'Unknown error')}"
                    )
            else:
                self.log_test(
                    "Webhook Configuration",
                    False,
                    f"HTTP error: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.log_test(
                "Webhook Configuration",
                False,
                f"Request failed: {str(e)}"
            )

    def test_bot_connectivity(self):
        """Test bot connectivity with Telegram"""
        print("🤖 Testing bot connectivity...")

        if not self.bot_token:
            self.log_test(
                "Bot Connectivity",
                False,
                "Bot token not available"
            )
            return

        try:
            # Get bot info
            api_url = f"https://api.telegram.org/bot{self.bot_token}/getMe"
            response = requests.get(api_url, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    bot_info = result.get("result", {})
                    self.log_test(
                        "Bot Connectivity",
                        True,
                        f"Bot connected successfully: @{bot_info.get('username', 'Unknown')}",
                        {
                            "username": bot_info.get("username"),
                            "first_name": bot_info.get("first_name"),
                            "id": bot_info.get("id")
                        }
                    )
                else:
                    self.log_test(
                        "Bot Connectivity",
                        False,
                        f"Bot API error: {result.get('description', 'Unknown error')}"
                    )
            else:
                self.log_test(
                    "Bot Connectivity",
                    False,
                    f"HTTP error: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.log_test(
                "Bot Connectivity",
                False,
                f"Request failed: {str(e)}"
            )

    def test_health_endpoints(self):
        """Test health check endpoints"""
        print("🏥 Testing health endpoints...")

        health_endpoints = [
            self.webhook_url.replace("/webhook/telegram", "/health"),
            self.webhook_url.replace("/webhook/telegram", "/")
        ]

        for endpoint in health_endpoints:
            try:
                response = requests.get(endpoint, timeout=10)

                if response.status_code == 200:
                    self.log_test(
                        f"Health Check - {endpoint.split('/')[-1] or 'root'}",
                        True,
                        f"Health endpoint responding: {response.status_code}",
                        {"response": response.text[:100]}
                    )
                else:
                    self.log_test(
                        f"Health Check - {endpoint.split('/')[-1] or 'root'}",
                        False,
                        f"Unexpected status: {response.status_code}",
                        {"response": response.text[:100]}
                    )

            except requests.exceptions.RequestException as e:
                self.log_test(
                    f"Health Check - {endpoint.split('/')[-1] or 'root'}",
                    False,
                    f"Request failed: {str(e)}"
                )

    def test_message_simulation(self):
        """Test message processing simulation"""
        print("💬 Testing message processing simulation...")

        # Simulate different types of messages
        test_messages = [
            {
                "name": "Start Command",
                "update": {
                    "update_id": 123456789,
                    "message": {
                        "message_id": 1,
                        "from": {"id": 12345, "is_bot": False, "first_name": "Test"},
                        "chat": {"id": 12345, "type": "private"},
                        "date": 1640995200,
                        "text": "/start"
                    }
                }
            },
            {
                "name": "Help Command",
                "update": {
                    "update_id": 123456790,
                    "message": {
                        "message_id": 2,
                        "from": {"id": 12345, "is_bot": False, "first_name": "Test"},
                        "chat": {"id": 12345, "type": "private"},
                        "date": 1640995200,
                        "text": "/help"
                    }
                }
            },
            {
                "name": "Photo Message",
                "update": {
                    "update_id": 123456791,
                    "message": {
                        "message_id": 3,
                        "from": {"id": 12345, "is_bot": False, "first_name": "Test"},
                        "chat": {"id": 12345, "type": "private"},
                        "date": 1640995200,
                        "photo": [{"file_id": "test_photo_id", "width": 100, "height": 100}]
                    }
                }
            }
        ]

        for test_msg in test_messages:
            try:
                response = requests.post(
                    self.webhook_url,
                    json=test_msg["update"],
                    timeout=10,
                    headers={"Content-Type": "application/json"}
                )

                if response.status_code in [200, 201]:
                    self.log_test(
                        f"Message Simulation - {test_msg['name']}",
                        True,
                        f"Message processed successfully: {response.status_code}",
                        {"response": response.text[:100]}
                    )
                else:
                    self.log_test(
                        f"Message Simulation - {test_msg['name']}",
                        False,
                        f"Message processing failed: {response.status_code}",
                        {"response": response.text[:100]}
                    )

            except requests.exceptions.RequestException as e:
                self.log_test(
                    f"Message Simulation - {test_msg['name']}",
                    False,
                    f"Request failed: {str(e)}"
                )

    def test_error_scenarios(self):
        """Test error scenarios"""
        print("⚠️  Testing error scenarios...")

        # Test invalid JSON
        try:
            response = requests.post(
                self.webhook_url,
                data="invalid json",
                timeout=10,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code >= 400:
                self.log_test(
                    "Error Handling - Invalid JSON",
                    True,
                    f"Properly handled invalid JSON: {response.status_code}",
                    {"response": response.text[:100]}
                )
            else:
                self.log_test(
                    "Error Handling - Invalid JSON",
                    False,
                    f"Unexpected response to invalid JSON: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.log_test(
                "Error Handling - Invalid JSON",
                False,
                f"Request failed: {str(e)}"
            )

        # Test missing required fields
        try:
            response = requests.post(
                self.webhook_url,
                json={},
                timeout=10,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code >= 400:
                self.log_test(
                    "Error Handling - Empty Payload",
                    True,
                    f"Properly handled empty payload: {response.status_code}",
                    {"response": response.text[:100]}
                )
            else:
                self.log_test(
                    "Error Handling - Empty Payload",
                    False,
                    f"Unexpected response to empty payload: {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.log_test(
                "Error Handling - Empty Payload",
                False,
                f"Request failed: {str(e)}"
            )

    def generate_report(self):
        """Generate test report"""
        print("\n" + "=" * 60)
        print("📊 TEST REPORT SUMMARY")
        print("=" * 60)

        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r["success"]])
        failed_tests = total_tests - passed_tests

        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")

        if failed_tests > 0:
            print(f"\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   • {result['test']}: {result['message']}")

        if passed_tests == total_tests:
            print("
🎉 All tests passed! Your webhook setup is working correctly."        else:
            print("
⚠️  Some tests failed. Please check the issues above and fix them before going to production."        print("\n📋 Recommendations:")
        if failed_tests > 0:
            print("   • Check your server logs for more details")
            print("   • Verify SSL certificate is valid")
            print("   • Ensure firewall allows HTTPS traffic")
            print("   • Check environment variables are set correctly")

        return {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": failed_tests,
            "success_rate": (passed_tests/total_tests*100) if total_tests > 0 else 0,
            "results": self.test_results
        }

    def run_all_tests(self):
        """Run all test suites"""
        print("🚀 Starting Telegram Webhook Testing Suite")
        print(f"Testing URL: {self.webhook_url}")
        print("=" * 60)

        # Run test suites
        self.test_endpoint_accessibility()
        self.test_webhook_configuration()
        self.test_bot_connectivity()
        self.test_health_endpoints()
        self.test_message_simulation()
        self.test_error_scenarios()

        # Generate report
        return self.generate_report()

def main():
    parser = argparse.ArgumentParser(description="Telegram Webhook Testing Suite")
    parser.add_argument("--webhook-url", required=True, help="Webhook URL to test")
    parser.add_argument("--bot-token", help="Telegram bot token (optional, uses env var)")
    parser.add_argument("--output-json", help="Output results to JSON file")

    args = parser.parse_args()

    # Validate webhook URL
    if not args.webhook_url.startswith("https://"):
        print("❌ Webhook URL must use HTTPS")
        sys.exit(1)

    # Create tester
    tester = WebhookTester(args.webhook_url, args.bot_token)

    # Run tests
    report = tester.run_all_tests()

    # Save to JSON if requested
    if args.output_json:
        with open(args.output_json, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\n💾 Results saved to: {args.output_json}")

    # Exit with appropriate code
    if report["failed_tests"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
