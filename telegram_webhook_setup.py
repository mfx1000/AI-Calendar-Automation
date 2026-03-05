#!/usr/bin/env python3
"""
Telegram Webhook Setup Script for Production

This script configures the Telegram bot to use webhooks instead of polling mode.
Perfect for production deployment with Cloud Run or any server.

Usage:
    python telegram_webhook_setup.py --webhook-url https://yourdomain.com/webhook/telegram

Features:
- Sets up webhook URL for production
- Configures proper webhook settings
- Provides testing commands
- Handles webhook verification
"""

import os
import sys
import asyncio
import argparse
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def setup_webhook(webhook_url: str, bot_token: str = None, drop_pending_updates: bool = True):
    """
    Set up Telegram webhook for the bot

    Args:
        webhook_url: The full webhook URL (e.g., https://yourdomain.com/webhook/telegram)
        bot_token: Telegram bot token (if not provided, uses environment variable)
        drop_pending_updates: Whether to drop pending updates when setting webhook
    """
    if not bot_token:
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not bot_token:
        print("❌ TELEGRAM_BOT_TOKEN not found in environment variables")
        return False

    print(f"🔧 Setting up webhook for bot...")
    print(f"   Webhook URL: {webhook_url}")
    print(f"   Bot Token: {bot_token[:10]}...{bot_token[-5:]}")

    # Telegram API endpoint for setting webhook
    api_url = f"https://api.telegram.org/bot{bot_token}/setWebhook"

    # Webhook parameters
    params = {
        "url": webhook_url,
        "drop_pending_updates": drop_pending_updates,
        "allowed_updates": ["message", "callback_query"]  # Only process these update types
    }

    try:
        print(f"📡 Making request to Telegram API...")
        response = requests.post(api_url, json=params, timeout=30)

        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                print("✅ Webhook setup successful!")
                print(f"   Response: {result.get('description', 'No description')}")
                return True
            else:
                print(f"❌ Webhook setup failed: {result.get('description', 'Unknown error')}")
                return False
        else:
            print(f"❌ HTTP Error {response.status_code}: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {str(e)}")
        return False

def remove_webhook(bot_token: str = None):
    """
    Remove webhook and switch back to polling mode
    """
    if not bot_token:
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not bot_token:
        print("❌ TELEGRAM_BOT_TOKEN not found in environment variables")
        return False

    print("🔄 Removing webhook (switching to polling mode)...")

    api_url = f"https://api.telegram.org/bot{bot_token}/deleteWebhook"
    params = {"drop_pending_updates": True}

    try:
        response = requests.post(api_url, json=params, timeout=30)

        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                print("✅ Webhook removed successfully!")
                print("   Bot is now in polling mode")
                return True
            else:
                print(f"❌ Failed to remove webhook: {result.get('description', 'Unknown error')}")
                return False
        else:
            print(f"❌ HTTP Error {response.status_code}: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {str(e)}")
        return False

def get_webhook_info(bot_token: str = None):
    """
    Get current webhook information
    """
    if not bot_token:
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not bot_token:
        print("❌ TELEGRAM_BOT_TOKEN not found in environment variables")
        return None

    print("📊 Getting webhook information...")

    api_url = f"https://api.telegram.org/bot{bot_token}/getWebhookInfo"

    try:
        response = requests.get(api_url, timeout=30)

        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                webhook_info = result.get("result", {})
                print("✅ Webhook information retrieved:")
                print(f"   URL: {webhook_info.get('url', 'Not set')}")
                print(f"   Has Custom Certificate: {webhook_info.get('has_custom_certificate', False)}")
                print(f"   Pending Update Count: {webhook_info.get('pending_update_count', 0)}")
                print(f"   Max Connections: {webhook_info.get('max_connections', 'Not set')}")
                print(f"   IP Address: {webhook_info.get('ip_address', 'Not set')}")

                if webhook_info.get('last_error_message'):
                    print(f"   Last Error: {webhook_info['last_error_message']}")

                return webhook_info
            else:
                print(f"❌ Failed to get webhook info: {result.get('description', 'Unknown error')}")
                return None
        else:
            print(f"❌ HTTP Error {response.status_code}: {response.text}")
            return None

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {str(e)}")
        return None

def test_webhook_endpoint(webhook_url: str):
    """
    Test if the webhook endpoint is accessible
    """
    print(f"🧪 Testing webhook endpoint: {webhook_url}")

    try:
        # Test GET request
        response = requests.get(webhook_url, timeout=10)

        if response.status_code == 200:
            print("✅ Webhook endpoint is accessible (GET)")
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text[:100]}...")
        else:
            print(f"⚠️  Webhook endpoint returned status {response.status_code}")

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

        response = requests.post(webhook_url, json=sample_update, timeout=10)

        if response.status_code in [200, 201]:
            print("✅ Webhook endpoint accepts POST requests")
            print(f"   Status: {response.status_code}")
            return True
        else:
            print(f"❌ Webhook endpoint rejected POST request: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Webhook endpoint test failed: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Telegram Webhook Setup for Production")
    parser.add_argument("--webhook-url", help="Full webhook URL (e.g., https://yourdomain.com/webhook/telegram)")
    parser.add_argument("--bot-token", help="Telegram bot token (optional, uses env var if not provided)")
    parser.add_argument("--remove", action="store_true", help="Remove webhook and switch to polling mode")
    parser.add_argument("--info", action="store_true", help="Get current webhook information")
    parser.add_argument("--test", action="store_true", help="Test webhook endpoint accessibility")
    parser.add_argument("--drop-updates", action="store_true", default=True, help="Drop pending updates when setting webhook")

    args = parser.parse_args()

    print("🚀 Telegram Webhook Setup Tool")
    print("=" * 50)

    if args.info:
        # Get webhook information
        webhook_info = get_webhook_info(args.bot_token)
        if webhook_info and webhook_info.get('url'):
            print("\n💡 Your bot is currently using webhooks")
            print("   To switch to polling mode, use: --remove")
        else:
            print("\n💡 Your bot is currently using polling mode")
            print("   To set up webhooks, use: --webhook-url https://yourdomain.com/webhook/telegram")

    elif args.remove:
        # Remove webhook
        success = remove_webhook(args.bot_token)
        if success:
            print("\n✅ Bot switched to polling mode successfully!")
            print("   You can now run the bot locally with polling.")
        else:
            print("\n❌ Failed to remove webhook")
            sys.exit(1)

    elif args.test and args.webhook_url:
        # Test webhook endpoint
        success = test_webhook_endpoint(args.webhook_url)
        if success:
            print("\n✅ Webhook endpoint test passed!")
        else:
            print("\n❌ Webhook endpoint test failed!")
            sys.exit(1)

    elif args.webhook_url:
        # Setup webhook
        print(f"🔧 Setting up webhook: {args.webhook_url}")

        # Test endpoint first
        print("\n🧪 Testing webhook endpoint accessibility...")
        endpoint_ok = test_webhook_endpoint(args.webhook_url)

        if not endpoint_ok:
            print("❌ Webhook endpoint is not accessible. Please check:")
            print("   1. Your server is running")
            print("   2. The URL is correct")
            print("   3. SSL certificate is valid")
            print("   4. Firewall allows incoming connections")
            sys.exit(1)

        print("\n✅ Webhook endpoint is accessible, proceeding with setup...")

        # Setup webhook
        success = setup_webhook(args.webhook_url, args.bot_token, args.drop_updates)

        if success:
            print("\n🎉 Webhook setup completed successfully!")
            print("\n📋 Next steps:")
            print("   1. Your bot is now using webhooks")
            print("   2. Test the bot by sending a message")
            print("   3. Monitor your server logs for webhook activity")
            print("   4. Use --info to check webhook status anytime")
        else:
            print("\n❌ Webhook setup failed!")
            sys.exit(1)

    else:
        # Show usage information
        print("📖 Usage Examples:")
        print()
        print("1. Set up webhook for production:")
        print("   python telegram_webhook_setup.py --webhook-url https://yourdomain.com/webhook/telegram")
        print()
        print("2. Check current webhook status:")
        print("   python telegram_webhook_setup.py --info")
        print()
        print("3. Remove webhook (switch to polling):")
        print("   python telegram_webhook_setup.py --remove")
        print()
        print("4. Test webhook endpoint:")
        print("   python telegram_webhook_setup.py --test --webhook-url https://yourdomain.com/webhook/telegram")
        print()
        print("🔧 Make sure your .env file contains:")
        print("   TELEGRAM_BOT_TOKEN=your_bot_token_here")
        print()
        print("📚 For more information, see the README or documentation.")

if __name__ == "__main__":
    main()
