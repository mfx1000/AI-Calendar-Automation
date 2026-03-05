#!/usr/bin/env python3
"""
Debug script to test the exact same conditions as production Telegram bot
"""

import os
import asyncio
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging like production
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def test_telegram_payment_flow():
    """Test the exact payment flow used by Telegram bot in production"""
    try:
        logger.info("🔧 Starting Telegram Payment Flow Test")

        # Import modules like the bot does
        from payment_handler import get_payment_handler_instance

        # Get payment handler instance (same as bot)
        logger.info("📋 Initializing payment handler...")
        payment_handler = get_payment_handler_instance()

        # Test data (same format as Telegram bot uses)
        telegram_id = "tg_1080912561"  # Real test user ID

        logger.info(f"🧪 Testing with user: {telegram_id}")

        # Test monthly payment link (same call as bot)
        logger.info("💳 Testing monthly payment link generation...")
        monthly_result = payment_handler.create_payment_link(telegram_id, "monthly", "telegram")

        logger.info(f"📊 Monthly result: {monthly_result}")

        if monthly_result["success"]:
            logger.info("✅ Monthly payment link generated successfully!")
            logger.info(f"   Payment Link: {monthly_result['payment_link']}")
        else:
            logger.error("❌ Monthly payment link failed!")
            logger.error(f"   Error: {monthly_result['error']}")

        # Test annual payment link (same call as bot)
        logger.info("💳 Testing annual payment link generation...")
        annual_result = payment_handler.create_payment_link(telegram_id, "annual", "telegram")

        logger.info(f"📊 Annual result: {annual_result}")

        if annual_result["success"]:
            logger.info("✅ Annual payment link generated successfully!")
            logger.info(f"   Payment Link: {annual_result['payment_link']}")
        else:
            logger.error("❌ Annual payment link failed!")
            logger.error(f"   Error: {annual_result['error']}")

        # Simulate the bot's logic
        logger.info("🤖 Simulating Telegram bot subscription prompt logic...")

        if monthly_result["success"] and annual_result["success"]:
            logger.info("✅ Both payment links successful - bot should show subscription options")

            # Format message like bot does
            subscription_text = f"""
🎯 Ready to extract your calendar events!

Choose your plan:
💼 Monthly Plan - $10/month
• 50 extractions per month
• 10 requests per day
• Standard support

🎉 Annual Plan - $100/year (Save $20!)
• 75 extractions per month
• 15 requests per day
• Priority support
• Bulk processing

💳 Select your plan:
• [Subscribe Monthly]({monthly_result['payment_link']})
• [Subscribe Annual]({annual_result['payment_link']})

After payment, your subscription will be activated automatically and you can use /connect to link your Google Calendar!
"""

            logger.info("📝 Bot would send this message:")
            logger.info(subscription_text)

        else:
            logger.error("❌ Payment link generation failed - bot would show error message")

            # This is where the bot shows the error message
            error_text = """
❌ Unable to generate payment links at this time.

Please try again in a few minutes or contact support if the issue persists.

You can also check /status to see your current subscription status.
"""
            logger.error("📝 Bot would send this error message:")
            logger.error(error_text)

        return monthly_result["success"] and annual_result["success"]

    except Exception as e:
        logger.error(f"❌ Test failed with exception: {e}")
        import traceback
        logger.error(f"📊 Full traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_telegram_payment_flow())
    print(f"\n🎯 Test Result: {'PASSED' if success else 'FAILED'}")
    exit(0 if success else 1)
