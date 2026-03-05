"""
Telegram Calendar Bot - Main Bot Implementation

A Telegram bot that extracts calendar events from images and adds them to Google Calendar.
Built with python-telegram-bot v20+ and maintains all functionality from the WhatsApp version.

Features:
- Calendar image processing with Google Gemini AI
- Google Calendar OAuth integration
- Firebase Firestore database
- Polar.sh subscription management
- Automatic usage reset scheduling
"""

import os
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from telegram.constants import ParseMode

from database import get_db_instance
from gemini_processor import gemini_processor
from google_calendar import calendar_manager
from payment_handler import get_payment_handler_instance
from message_templates import *

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramCalendarBot:
    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")

        # Initialize bot application
        self.application = ApplicationBuilder().token(self.bot_token).build()

        # Storage for pending events (user_id -> events)
        self.pending_events: Dict[int, List[Dict[str, Any]]] = {}

        # Setup handlers
        self.setup_handlers()

        # Mark as initialized - but this is OUR flag, not the bot's internal flag
        self._initialized = True

    def setup_handlers(self):
        """Setup all command and message handlers"""

        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("connect", self.connect_command))
        self.application.add_handler(CommandHandler("disconnect", self.disconnect_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(CommandHandler("cancel", self.cancel_command))

        # Message handlers
        self.application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
        self.application.add_handler(MessageHandler(filters.Document.IMAGE, self.handle_document))
        self.application.add_handler(MessageHandler(filters.TEXT, self.handle_text))

        # Callback query handler for inline keyboards
        self.application.add_handler(CallbackQueryHandler(self.handle_callback))

        # Error handler
        self.application.add_error_handler(self.error_handler)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        user_id = user.id
        chat_id = update.effective_chat.id

        # Validate chat ID before proceeding
        if not await self._is_valid_chat_id(chat_id):
            logger.warning(f"Rejected /start command from invalid chat ID: {chat_id}")
            return

        # Create or get user
        telegram_id = f"tg_{user_id}"
        db_user = await get_db_instance().get_user_by_telegram(telegram_id)

        if not db_user:
            db_user = await get_db_instance().create_user(telegram_id, "telegram")

        welcome_text = f"""
👋 Hi {user.first_name}! I help extract events from calendar images.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /status, /help, /cancel

Not sure? Send /help for examples.
"""

        await update.message.reply_text(welcome_text)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        chat_id = update.effective_chat.id

        # Validate chat ID before proceeding
        if not await self._is_valid_chat_id(chat_id):
            logger.warning(f"Rejected /help command from invalid chat ID: {chat_id}")
            return

        help_text = """
🤖 Calendar Bot Help

📷 **Main Function**: Send calendar images to extract events

⚙️ **Commands**:
• /connect - Link Google Calendar
• /disconnect - Remove calendar connection
• /status - Show account info
• /cancel - End subscription
• /help - Show this message

💡 **Tips**:
• Send clear photos of schedules/calendars
• Works with weekly, daily, or event schedules
• Events are added based on current date

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /status, /help, /cancel
"""

        await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)

    async def connect_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /connect command"""
        user = update.effective_user
        user_id = user.id
        telegram_id = f"tg_{user_id}"

        # Check subscription status
        db_user = await get_db_instance().get_user_by_telegram(telegram_id)
        if not db_user or db_user["subscription_status"] != "active":
            await update.message.reply_text(
                "❌ You need an active subscription to connect Google Calendar.\n\n"
                "Send me a calendar image to get started with subscription options."
            )
            return

        try:
            # Generate OAuth URL
            oauth_url = calendar_manager.create_oauth_flow(telegram_id)

            keyboard = [[InlineKeyboardButton("🔗 Connect Google Calendar", url=oauth_url)]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            connect_text = f"""
📅 Connect Your Google Calendar

To add events directly to your calendar, I need permission to access your Google Calendar.

🔗 **Click the button below to connect securely:**

⚠️ **Important:** After authorizing, you'll be redirected back and your calendar will be connected automatically.

**Next Steps:**
1. Click "Connect Google Calendar" below
2. Sign in with your Google account
3. Grant calendar access permissions
4. You'll be redirected and your calendar will be connected!

Your calendar connection enables automatic event syncing when you send calendar images.
"""

            await update.message.reply_text(
                connect_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )

        except Exception as e:
            logger.error(f"Error generating OAuth URL: {e}")
            await update.message.reply_text(
                "❌ Error generating connection link. Please check your Google API credentials and try again."
            )

    async def disconnect_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /disconnect command"""
        user = update.effective_user
        user_id = user.id
        telegram_id = f"tg_{user_id}"

        try:
            success = await calendar_manager.disconnect_calendar(telegram_id)

            if success:
                await update.message.reply_text(
                    "✅ Google Calendar disconnected successfully.\n"
                    "Your subscription remains active.\n\n"
                    "Use /connect to reconnect anytime."
                )
            else:
                await update.message.reply_text(
                    "❌ Failed to disconnect calendar. Please try again."
                )

        except Exception as e:
            logger.error(f"Error disconnecting calendar: {e}")
            await update.message.reply_text(
                "❌ Error disconnecting calendar. Please try again later."
            )

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        user = update.effective_user
        user_id = user.id
        telegram_id = f"tg_{user_id}"

        try:
            db_user = await get_db_instance().get_user_by_telegram(telegram_id)
            if not db_user:
                await update.message.reply_text(
                    "❌ User not found. Please send /start to initialize."
                )
                return

            # Get calendar status
            calendar_tokens = await get_db_instance().get_calendar_tokens(telegram_id)
            calendar_status = "✅ Connected" if calendar_tokens else "❌ Not Connected"

            # Check if this is a newly connected calendar
            await self._check_and_show_calendar_success(update, telegram_id, calendar_tokens)

            # Format status message
            status_text = await self._get_account_status_message(db_user, calendar_status)

            await update.message.reply_text(
                status_text,
                parse_mode=ParseMode.MARKDOWN
            )

        except Exception as e:
            logger.error(f"Error getting status: {e}")
            await update.message.reply_text(
                "❌ Error retrieving status. Please try again later."
            )

    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /cancel command - redirect to customer portal"""
        user = update.effective_user
        user_id = user.id
        telegram_id = f"tg_{user_id}"

        db_user = await get_db_instance().get_user_by_telegram(telegram_id)
        if not db_user or db_user["subscription_status"] != "active":
            await update.message.reply_text(
                "❌ No active subscription found to manage."
            )
            return

        # Try to get customer portal URL for subscription management
        try:
            payment_handler = get_payment_handler_instance()
            portal_result = await payment_handler.cancel_subscription(telegram_id, "telegram")

            if portal_result.get("success") and portal_result.get("portal_url"):
                # Customer portal available - redirect user there
                portal_url = portal_result["portal_url"]

                portal_message = f"""
🔗 **Manage Your Subscription**

To cancel, modify, or manage your subscription, please visit your secure customer portal:

👉 **[{portal_url}]({portal_url})**

This portal allows you to:
• ✅ Cancel your subscription
• 🔄 Change payment methods
• 📊 View billing history
• 📄 Download invoices
• ⚙️ Update account settings

⚠️ **Important Notes:**
• Your access continues until the end of your current billing period
• No immediate changes will occur until you confirm in the portal
• You can reactivate anytime if you change your mind

After making changes in the portal, they will be reflected here automatically.
"""

                await update.message.reply_text(
                    portal_message,
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=True
                )

            elif portal_result.get("environment_issue"):
                # Environment mismatch - user paid in different environment
                environment_message = f"""
⚠️ **Subscription Management Issue**

It looks like your subscription was created in a different environment. This can happen when switching between sandbox and production.

**What this means:**
• Your subscription data exists but isn't accessible in the current environment
• You can still manage your subscription through Polar.sh directly

**Recommended Actions:**
1. **Contact Support:** Please send your user ID `{telegram_id}` to our support team
2. **They can help you:**
   - Access your subscription directly
   - Transfer subscription data if needed
   - Cancel or modify your subscription

**Your subscription remains active** until manually cancelled.

We apologize for the inconvenience and will resolve this for you.
"""

                await update.message.reply_text(
                    environment_message,
                    parse_mode=ParseMode.MARKDOWN
                )

            elif portal_result.get("auth_issue"):
                # Authentication issue with Polar.sh
                auth_message = f"""
🔐 **Authentication Issue**

We're having trouble connecting to the payment system at the moment.

**What you can do:**
• **Try again in a few minutes**
• **Contact support** if the issue persists
• **Your subscription remains active**

This is usually a temporary issue that resolves automatically.

We apologize for the inconvenience.
"""

                await update.message.reply_text(auth_message)

            elif portal_result.get("api_error"):
                # General API error
                api_message = f"""
⚙️ **System Maintenance**

The subscription management system is currently undergoing maintenance.

**What this means:**
• Your subscription remains **fully active**
• All features continue to work normally
• You can still use the bot without interruption

**Please try again later or contact support if you need immediate assistance.**

Thank you for your patience.
"""

                await update.message.reply_text(api_message)

            else:
                # Generic error - fallback to direct cancellation
                error_details = portal_result.get("error", "Unknown error occurred")

                keyboard = [
                    [InlineKeyboardButton("✅ Yes, Cancel Now", callback_data="cancel_confirm")],
                    [InlineKeyboardButton("❌ Keep Subscription", callback_data="cancel_deny")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)

                await update.message.reply_text(
                    f"🔗 **Subscription Management**\n\n"
                    f"Unable to access customer portal at the moment.\n"
                    f"Error: {error_details}\n\n"
                    f"Would you like to cancel your subscription directly?\n\n"
                    f"⚠️ **Warning:** This will immediately stop your subscription.",
                    reply_markup=reply_markup
                )

        except Exception as e:
            logger.error(f"Error getting customer portal: {e}")

            # Ultimate fallback
            await update.message.reply_text(
                "❌ **Service Temporarily Unavailable**\n\n"
                "We're experiencing technical difficulties accessing the subscription management system.\n\n"
                "**Your subscription remains active** - all features continue to work normally.\n\n"
                "Please try again in a few minutes or contact support if you need immediate assistance.\n\n"
                "We apologize for the inconvenience."
            )

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo messages (calendar images)"""
        user = update.effective_user
        user_id = user.id
        telegram_id = f"tg_{user_id}"

        try:
            # Show typing indicator
            await update.message.chat.send_action("typing")

            # Check subscription status
            db_user = await get_db_instance().get_user_by_telegram(telegram_id)
            if not db_user or db_user["subscription_status"] != "active":
                await self._show_subscription_prompt(update, telegram_id)
                return

            # Check usage limits
            if not await self._check_usage_limits(update, telegram_id, db_user):
                return

            # Check calendar connection (only if Google Calendar is enabled)
            if hasattr(calendar_manager, 'enabled') and calendar_manager.enabled:
                calendar_tokens = await get_db_instance().get_calendar_tokens(telegram_id)
                if not calendar_tokens:
                    await self._show_calendar_connection_prompt(update, telegram_id)
                    return

            # Send processing message
            processing_msg = await update.message.reply_text(
                "🔄 Processing your calendar image...\n\n"
                "This usually takes 5-10 seconds. Please wait!"
            )

            # Download the photo
            photo = update.message.photo[-1]  # Get highest resolution
            photo_file = await photo.get_file()

            # Download as bytes
            image_data = await photo_file.download_as_bytearray()

            # Process with Gemini
            processing_result = await gemini_processor.process_calendar_image(bytes(image_data), telegram_id)

            # Delete processing message
            await processing_msg.delete()

            if not processing_result["success"] or not processing_result["events"]:
                await update.message.reply_text(
                    "❌ No events found in this image.\n\n"
                    "💡 Tips for better results:\n"
                    "• Make sure the image shows a clear calendar/schedule\n"
                    "• Include dates, times, and event names\n"
                    "• Avoid blurry or cropped images"
                )
                return

            # Format events for confirmation
            formatted_events = gemini_processor.format_events_for_confirmation(processing_result["events"])

            # Create confirmation keyboard
            keyboard = [
                [InlineKeyboardButton("✅ Add Events to Calendar", callback_data="confirm_yes")],
                [InlineKeyboardButton("❌ Cancel", callback_data="confirm_no")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Send confirmation message
            confirmation_text = f"""
✅ Found {processing_result['event_count']} events!

{formatted_events}

Ready to add all events? Choose an option below:
"""

            await update.message.reply_text(
                confirmation_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )

            # Store pending events
            self.pending_events[user_id] = processing_result["events"]

        except Exception as e:
            logger.error(f"Error processing photo: {e}")
            await update.message.reply_text(
                "❌ Error processing image. Please try again."
            )

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle document messages (images sent as documents)"""
        # For now, treat as photo - could add more validation later
        await self.handle_photo(update, context)

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        user = update.effective_user
        user_id = user.id
        text = update.message.text.strip()

        # Handle subscription payment confirmation
        if self._is_payment_confirmation(text):
            await update.message.reply_text(
                "🎉 Payment received! Your subscription is now active.\n\n"
                "Use /connect to link your Google Calendar and start processing images."
            )
            return

        # Handle other text - could be commands or responses
        await update.message.reply_text(
            f"Unrecognized command: {text}\n\n"
            "Use /help to see available commands or send a calendar image to get started."
        )

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline keyboards"""
        query = update.callback_query
        user_id = query.from_user.id
        data = query.data

        try:
            if data == "confirm_yes":
                await self._handle_confirmation_yes(query, user_id)
            elif data == "confirm_no":
                await self._handle_confirmation_no(query, user_id)
            elif data == "cancel_confirm":
                await self._handle_cancel_confirm(query, user_id)
            elif data == "cancel_deny":
                await query.edit_message_text(
                    "👍 Subscription cancellation cancelled. Your subscription remains active."
                )
            else:
                await query.answer("Unknown action")

        except Exception as e:
            logger.error(f"Error handling callback: {e}")
            await query.answer("An error occurred. Please try again.")

    async def _handle_confirmation_yes(self, query, user_id: int):
        """Handle user confirmation to add events"""
        telegram_id = f"tg_{user_id}"

        try:
            # Get pending events
            pending_events = self.pending_events.get(user_id)
            if not pending_events:
                await query.edit_message_text("❌ No pending events found.")
                return

            # Update message to show processing
            await query.edit_message_text("🔄 Adding events to your Google Calendar...")

            # Add events to calendar
            calendar_result = await calendar_manager.add_events_to_calendar(telegram_id, pending_events)

            if calendar_result["success"]:
                # Update usage
                await get_db_instance().update_user_usage(telegram_id)
                await get_db_instance().update_user_usage(telegram_id, "daily")
                await get_db_instance().log_usage(telegram_id, len(pending_events), True)

                success_text = f"""
🎉 Success! {calendar_result["events_added"]} events added to your Google Calendar.

📷 Send me another calendar photo to get started
⚙️ Use /status to check your usage
"""

                await query.edit_message_text(success_text)

                # Clear pending events
                self.pending_events.pop(user_id, None)

            else:
                error_text = """
❌ Failed to add events to your calendar.

This might be because:
• Your calendar connection expired
• Google Calendar is temporarily unavailable

Try using /connect to reconnect your calendar.
"""
                await query.edit_message_text(error_text)
                await get_db_instance().log_usage(telegram_id, 0, False, calendar_result.get("error", "Calendar error"))

        except Exception as e:
            logger.error(f"Error in confirmation yes: {e}")
            await query.edit_message_text("❌ Error adding events. Please try again.")

    async def _handle_confirmation_no(self, query, user_id: int):
        """Handle user rejection to add events"""
        await query.edit_message_text(
            "👍 Events cancelled.\n\n"
            "📷 Send me another calendar photo to get started"
        )

        # Clear pending events
        self.pending_events.pop(user_id, None)

    async def _handle_cancel_confirm(self, query, user_id: int):
        """Handle subscription cancellation confirmation"""
        telegram_id = f"tg_{user_id}"

        try:
            payment_handler = get_payment_handler_instance()
            cancel_result = await payment_handler.cancel_subscription(telegram_id, "telegram")

            if cancel_result["success"]:
                if "portal_url" in cancel_result:
                    # Customer portal approach - provide link for user to manage subscription
                    portal_message = f"""
🔗 **Manage Your Subscription**

To cancel or modify your subscription, please visit your customer portal:

👉 **[{cancel_result['portal_url']}]({cancel_result['portal_url']})**

This will allow you to:
• Cancel your subscription
• Update payment methods
• View billing history
• Download invoices

After visiting the portal, your changes will be reflected automatically.

⚠️ **Note:** Your access continues until the end of your current billing period.
"""

                    await query.edit_message_text(
                        portal_message,
                        parse_mode=ParseMode.MARKDOWN,
                        disable_web_page_preview=True
                    )
                else:
                    # Direct cancellation succeeded
                    await query.edit_message_text(
                        "✅ Subscription cancelled successfully.\n\n"
                        "No future charges will occur.\n"
                        "Your access continues until the end of your current billing period.\n\n"
                        "Miss us? Contact support to reactivate anytime!"
                    )
            else:
                await query.edit_message_text(
                    "❌ Failed to cancel subscription. Please try again later or contact support."
                )

        except Exception as e:
            logger.error(f"Error canceling subscription: {e}")
            await query.edit_message_text(
                "❌ Error canceling subscription. Please try again later."
            )

    def _is_payment_confirmation(self, text: str) -> bool:
        """Check if message is a payment confirmation"""
        payment_keywords = ["PAID", "PAYMENT", "SUBSCRIBED", "SUCCESS", "THANK YOU"]
        return any(keyword in text.upper() for keyword in payment_keywords)

    async def _check_usage_limits(self, update, telegram_id: str, db_user: Dict[str, Any]) -> bool:
        """Check if user has reached usage limits"""
        try:
            # Check monthly limit
            if db_user["monthly_usage"] >= db_user["monthly_limit"]:
                reset_date = self._get_monthly_reset_date()
                limit_message = format_monthly_limit_message(db_user["monthly_limit"], reset_date)
                await update.message.reply_text(limit_message)
                return False

            # Check daily limit
            if db_user["daily_usage"] >= db_user["daily_limit"]:
                limit_message = format_daily_limit_message(db_user["daily_limit"])
                await update.message.reply_text(limit_message)
                return False

            return True

        except Exception as e:
            logger.error(f"Error checking usage limits: {e}")
            return False

    async def _show_subscription_prompt(self, update, telegram_id: str):
        """Show subscription options with real payment links"""
        try:
            print(f"🤖 BOT: _show_subscription_prompt called for user: {telegram_id}")

            # Create payment links for both plans
            payment_handler = get_payment_handler_instance()
            print(f"🤖 BOT: Got payment handler instance: {payment_handler}")

            monthly_result = payment_handler.create_payment_link(telegram_id, "monthly", "telegram")
            print(f"🤖 BOT: Monthly payment link result: {monthly_result}")

            annual_result = payment_handler.create_payment_link(telegram_id, "annual", "telegram")
            print(f"🤖 BOT: Annual payment link result: {annual_result}")

            if monthly_result["success"] and annual_result["success"]:
                print(f"🤖 BOT: Both payment links successful, showing subscription options")
                subscription_text = f"""
🎯 Ready to extract your calendar events!

Choose your plan:
💼 Monthly Plan - $10/month
• 50 extractions per month
• 10 requests per day
• Standard support

🎉 Annual Plan - $100/year (Save $20!)
• 75 extractions per month
• Unlimited requests
• Priority support
• Bulk processing

💳 Select your plan:
• [Subscribe Monthly]({monthly_result['payment_link']})
• [Subscribe Annual]({annual_result['payment_link']})

After payment, your subscription will be activated automatically and you can use /connect to link your Google Calendar!
"""

                await update.message.reply_text(
                    subscription_text,
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=True
                )
            else:
                # Detailed error handling for payment link creation failures
                await self._handle_payment_link_error(update, monthly_result, annual_result)

        except Exception as e:
            logger.error(f"Error showing subscription prompt: {e}")
            await update.message.reply_text(
                "❌ Error loading subscription options. Please try again later."
            )

    async def _handle_payment_link_error(self, update, monthly_result: Dict[str, Any], annual_result: Dict[str, Any]):
        """Handle payment link creation errors with detailed diagnostics"""
        try:
            # Log detailed error information for debugging
            logger.error(f"Payment link creation failed:")
            logger.error(f"Monthly result: {monthly_result}")
            logger.error(f"Annual result: {annual_result}")

            # Determine the type of error
            monthly_error = monthly_result.get("error", "")
            annual_error = annual_result.get("error", "")

            # Check for common error patterns
            if "Product IDs not configured" in monthly_error or "Product IDs not configured" in annual_error:
                # Configuration issue - product IDs not set up
                error_text = """
⚙️ **Payment System Configuration Issue**

The payment system is not fully configured yet. This typically means:

• Payment products haven't been created in Polar.sh yet
• Product IDs need to be configured in the environment
• Payment integration is still in setup phase

**What you can do:**
• Contact support to complete the payment setup
• Try again later when the payment system is fully configured
• Use /status to check your current subscription status

We apologize for the inconvenience and are working to resolve this.
"""
            elif "checkout" in monthly_error.lower() or "checkout" in annual_error.lower():
                # API error from Polar.sh
                error_text = """
🔗 **Payment Service Temporarily Unavailable**

The payment service is experiencing issues. This could be due to:

• Temporary outage of the payment provider
• Network connectivity issues
• API rate limiting

**Recommended actions:**
• Try again in a few minutes
• Check your internet connection
• Contact support if the issue persists

Your subscription status remains unchanged.
"""
            elif "authentication" in monthly_error.lower() or "authentication" in annual_error.lower():
                # Authentication issue
                error_text = """
🔐 **Payment Authentication Issue**

There seems to be an authentication problem with the payment system.

**What this means:**
• Payment credentials may need to be refreshed
• There might be an environment configuration issue

**Please:**
• Try again in a few minutes
• Contact support if the issue continues
• Your data is safe and subscription status is unchanged
"""
            else:
                # Generic error with more details
                error_text = f"""
❌ **Payment Link Generation Failed**

We're having trouble generating payment links at the moment.

**Error Details:**
• Monthly plan: {"✅ OK" if monthly_result.get("success") else "❌ Failed"}
• Annual plan: {"✅ OK" if annual_result.get("success") else "❌ Failed"}

**Troubleshooting:**
• Try again in a few minutes
• Check your internet connection
• Contact support if the issue persists

**Alternative:**
• Use /status to check your current subscription status
• Contact support for manual subscription assistance

We apologize for the inconvenience.
"""

            await update.message.reply_text(error_text, parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error handling payment link error: {e}")
            # Ultimate fallback
            await update.message.reply_text(
                "❌ Unable to generate payment links at this time.\n\n"
                "Please try again in a few minutes or contact support if the issue persists.\n\n"
                "You can also check /status to see your current subscription status."
            )

    async def _show_calendar_connection_prompt(self, update, telegram_id: str):
        """Show calendar connection prompt"""
        try:
            oauth_url = calendar_manager.create_oauth_flow(telegram_id)

            keyboard = [[InlineKeyboardButton("🔗 Connect Google Calendar", url=oauth_url)]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            connect_text = """
📅 Connect Your Google Calendar

To add events directly to your calendar, I need permission to access your Google Calendar.

🔗 Click the button below to connect securely:
"""

            await update.message.reply_text(
                connect_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )

        except Exception as e:
            logger.error(f"Error showing calendar connection: {e}")
            await update.message.reply_text(
                "❌ Error generating connection link. Please try /connect command."
            )

    async def _check_and_show_calendar_success(self, update, telegram_id: str, calendar_tokens: Optional[Dict[str, Any]]):
        """Check if user has newly connected calendar and show success message"""
        if not calendar_tokens:
            return

        try:
            # Check if we should show the success message
            # We'll use a simple approach: check if calendar was connected recently
            # by looking at a user preference or recent connection flag

            # Get user data to check for recent connection
            db_user = await get_db_instance().get_user_by_telegram(telegram_id)
            if not db_user:
                return

            # Check if there's a flag indicating we should show success message
            # This could be set by the OAuth callback or we can infer it
            user_prefs = db_user.get("preferences", {})
            show_success = user_prefs.get("show_calendar_success", False)

            if show_success:
                # Show the success message
                await update.message.reply_text(CALENDAR_CONNECTED_SUCCESS_MESSAGE)

                # Clear the flag so we don't show it again
                await get_db_instance().update_user_preferences(telegram_id, {"show_calendar_success": False})

                logger.info(f"✅ Showed calendar connection success message for {telegram_id}")

        except Exception as e:
            logger.error(f"Error checking calendar success for {telegram_id}: {e}")
            # Don't show error to user, just log it

    async def _get_account_status_message(self, db_user: Dict[str, Any], calendar_status: str) -> str:
        """Generate account status message"""
        subscription_plan = db_user.get("subscription_plan", "None")
        monthly_usage = db_user.get("monthly_usage", 0)
        monthly_limit = db_user.get("monthly_limit", 0)
        daily_usage = db_user.get("daily_usage", 0)
        daily_limit = db_user.get("daily_limit", 0)

        reset_date = self._get_monthly_reset_date()
        expiry_date = db_user.get("subscription_end_date", "N/A")

        return f"""
📊 Your Account Status

💼 Plan: {subscription_plan}
📅 Usage: {monthly_usage}/{monthly_limit} this month
🗓️ Daily: {daily_usage}/{daily_limit} today
📆 Resets: {reset_date}
📱 Calendar: {calendar_status}
⏰ Expires: {expiry_date}

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /status, /help, /cancel
"""

    def _get_monthly_reset_date(self) -> str:
        """Get monthly reset date"""
        today = date.today()
        if today.month == 12:
            reset_date = today.replace(year=today.year + 1, month=1, day=1)
        else:
            reset_date = today.replace(month=today.month + 1, day=1)
        return reset_date.strftime("%m/%d/%Y")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")

        # Handle specific error types
        if context.error:
            error_message = str(context.error).lower()

            # Handle "Chat not found" errors (common with test data)
            if "chat not found" in error_message:
                logger.warning("Chat not found error - likely from test data with fake chat IDs")
                return  # Don't try to send error message to non-existent chat

            # Handle bot initialization errors - CRITICAL: Don't try to send messages if bot is not initialized
            if "not initialized" in error_message:
                logger.error("Bot initialization error - cannot send error message to user")
                return

            # Handle network/rate limiting errors
            if "network" in error_message or "timeout" in error_message or "rate limit" in error_message:
                logger.warning(f"Network/rate limit error: {context.error}")
                return

        # Send error message to user if possible, but only for real users
        # CRITICAL: Check if bot is properly initialized before trying to send messages
        if isinstance(update, Update) and update.effective_message:
            try:
                # Check if bot is properly initialized before sending messages
                if not hasattr(self.application, 'bot') or not self.application.bot:
                    logger.error("Cannot send error message - bot not initialized")
                    return

                # Check if this is a real chat (not a test with fake ID)
                chat_id = update.effective_chat.id
                if await self._is_valid_chat_id(chat_id):
                    await update.effective_message.reply_text(
                        "❌ An unexpected error occurred. Please try again."
                    )
                else:
                    logger.warning(f"Skipping error message to invalid chat ID: {chat_id}")
            except Exception as send_error:
                logger.error(f"Failed to send error message to user: {send_error}")

    async def _is_valid_chat_id(self, chat_id: int) -> bool:
        """Check if a chat ID is valid (not a fake test ID)"""
        try:
            # Basic validation: check if it's a reasonable numeric value
            # Telegram chat IDs are typically 9-10 digits for users
            if not isinstance(chat_id, int) or chat_id <= 0:
                return False

            # Convert to string for length check
            chat_id_str = str(abs(chat_id))

            # Telegram user chat IDs are usually 9-10 digits
            # Group chat IDs are negative and longer
            # Channel IDs are negative and longer
            if len(chat_id_str) < 8:  # Too short for real Telegram IDs
                logger.warning(f"Suspiciously short chat ID: {chat_id}")
                return False

            if len(chat_id_str) > 15:  # Too long for real Telegram IDs
                logger.warning(f"Suspiciously long chat ID: {chat_id}")
                return False

            # Check for obviously fake patterns (like sequential numbers)
            # This helps catch test data like 12345, 123456, etc.
            if chat_id_str in ['12345', '123456', '123456789', '987654321']:
                logger.warning(f"Obviously fake chat ID detected: {chat_id}")
                return False

            return True

        except Exception as e:
            logger.error(f"Error validating chat ID {chat_id}: {e}")
            return False

    def run_polling(self):
        """Run bot with polling (for development)"""
        logger.info("🚀 Starting Telegram Calendar Bot with polling...")
        self.application.run_polling()

    def run_webhook(self, webhook_url: str, port: int = 8000):
        """Run bot with webhook (for production)"""
        logger.info(f"🚀 Starting Telegram Calendar Bot with webhook on port {port}")
        self.application.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=f"/webhook/telegram/{self.bot_token.split(':')[0]}",
            webhook_url=webhook_url
        )

# Note: No global bot instance created here
# Bot instances should be created within async contexts to avoid event loop issues
# Use: bot = TelegramCalendarBot() within an async function
