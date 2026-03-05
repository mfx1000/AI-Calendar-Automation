#!/usr/bin/env python3
"""
Test script to verify Telegram bot payment flow works correctly with async contexts
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_telegram_bot_payment_flow():
    """Test the Telegram bot payment flow to ensure it works in async contexts"""
    try:
        # Import required modules
        from telegram_bot import TelegramCalendarBot
        from telegram import Update, User, Chat, Message
        from telegram.ext import ContextTypes

        print("🧪 Testing Telegram Bot Payment Flow")
        print("=" * 50)

        # Create a mock update for a first-time user sending a photo
        user = User(id=123456789, first_name="Test", is_bot=False)
        chat = Chat(id=123456789, type="private")
        message = Message(
            message_id=1,
            date=None,
            chat=chat,
            from_user=user,
            text=None,
            photo=[type('PhotoSize', (), {
                'file_id': 'test_file_id',
                'file_unique_id': 'test_unique_id',
                'width': 100,
                'height': 100,
                'file_size': 1000
            })()],
            caption=None
        )

        # Create mock update
        update = Update(update_id=1, message=message)

        # Create mock context
        context = ContextTypes.DEFAULT_TYPE

        # Create bot instance
        print("🤖 Creating bot instance...")
        bot = TelegramCalendarBot()

        print("📸 Simulating first-time user sending calendar image...")

        # This should trigger the subscription prompt since user is not active
        try:
            await bot.handle_photo(update, context)
            print("✅ Bot handled photo successfully (subscription prompt should be shown)")
        except Exception as e:
            print(f"❌ Error handling photo: {e}")
            import traceback
            traceback.print_exc()
            return False

        print("\n📊 Test Results:")
        print("🎉 Telegram bot payment flow test completed successfully!")
        print("   - Bot instance created without errors")
        print("   - Photo handling completed (would show subscription prompt for first-time user)")
        print("   - No async/sync context issues detected")

        return True

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Run the async test
    success = asyncio.run(test_telegram_bot_payment_flow())
    sys.exit(0 if success else 1)
