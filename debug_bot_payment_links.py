#!/usr/bin/env python3
"""
Debug Bot Payment Link Generation

This script simulates what the bot does when generating payment links
to identify why production URLs are being used.
"""

import os
import sys
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def debug_environment():
    """Debug current environment configuration"""
    print("🔍 Environment Debug")
    print("=" * 50)

    print(f"POLAR_ACCESS_TOKEN: {os.getenv('POLAR_ACCESS_TOKEN')[:20]}..." if os.getenv('POLAR_ACCESS_TOKEN') else "Not set")
    print(f"POLAR_MONTHLY_PRODUCT_ID: {os.getenv('POLAR_MONTHLY_PRODUCT_ID')}")
    print(f"POLAR_ANNUAL_PRODUCT_ID: {os.getenv('POLAR_ANNUAL_PRODUCT_ID')}")

    # Check if there are any other POLAR variables
    polar_vars = [var for var in os.environ.keys() if 'POLAR' in var]
    print(f"All POLAR variables: {polar_vars}")

def simulate_bot_payment_generation():
    """Simulate what the bot does when generating payment links"""
    print("\n🤖 Simulating Bot Payment Link Generation")
    print("=" * 50)

    # Import the payment handler (this is what the bot uses)
    try:
        from payment_handler import payment_handler

        print("✅ Payment handler imported successfully")
        print(f"API Base URL: {payment_handler.api_base_url}")

        # Simulate user identifier
        user_identifier = "tg_123456789"

        # Generate payment links (this is what the bot does)
        print("\nGenerating Monthly Link...")
        monthly_result = payment_handler.create_payment_link(user_identifier, "monthly", "telegram")

        print("\nGenerating Annual Link...")
        annual_result = payment_handler.create_payment_link(user_identifier, "annual", "telegram")

        print("\n📊 RESULTS:")
        print("=" * 30)

        if monthly_result["success"]:
            print("✅ Monthly Link:")
            print(f"   URL: {monthly_result['payment_link']}")
            print(f"   Is Sandbox: {'sandbox.polar.sh' in monthly_result['payment_link']}")
        else:
            print(f"❌ Monthly Link Failed: {monthly_result['error']}")

        if annual_result["success"]:
            print("✅ Annual Link:")
            print(f"   URL: {annual_result['payment_link']}")
            print(f"   Is Sandbox: {'sandbox.polar.sh' in annual_result['payment_link']}")
        else:
            print(f"❌ Annual Link Failed: {annual_result['error']}")

    except Exception as e:
        print(f"❌ Error importing payment handler: {e}")
        import traceback
        traceback.print_exc()

def check_for_live_product_ids():
    """Check if there are any live/production product IDs in the code"""
    print("\n🔍 Checking for Live Product IDs")
    print("=" * 50)

    # Search for any hardcoded product IDs that might be live
    import subprocess
    try:
        result = subprocess.run(['grep', '-r', 'prod_', '--include=*.py', '.'], capture_output=True, text=True)
        if result.stdout:
            print("Found product IDs in code:")
            for line in result.stdout.split('\n'):
                if line.strip():
                    print(f"  {line}")
        else:
            print("No hardcoded product IDs found")
    except Exception as e:
        print(f"Error searching for product IDs: {e}")

def main():
    """Main debug function"""
    print("🚀 Bot Payment Link Debug Tool")
    print("This will help identify why the bot is generating production URLs\n")

    debug_environment()
    check_for_live_product_ids()
    simulate_bot_payment_generation()

    print("\n" + "=" * 70)
    print("🎯 POSSIBLE ISSUES:")
    print("=" * 70)

    print("1. 🔍 Check if .env has correct sandbox product IDs")
    print("2. 🔍 Check if payment_handler.py is using correct API base URL")
    print("3. 🔍 Check if there are hardcoded live product IDs in code")
    print("4. 🔍 Check if bot is using different environment file")
    print("5. 🔍 Check if there are cached Python modules")

    print("\n🔧 QUICK FIXES:")
    print("- Clear Python cache: find . -name '__pycache__' -exec rm -rf {} +")
    print("- Restart bot: kill any running bot processes")
    print("- Verify .env has correct sandbox product IDs")
    print("- Check payment_handler.py API base URL")

if __name__ == "__main__":
    main()
