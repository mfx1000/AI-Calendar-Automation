"""
Message templates for WhatsApp Calendar Bot
All templates use exact formatting as specified in requirements
"""

# Core Interface Messages
WELCOME_MESSAGE = """
👋 Hi! I help extract events from calendar images.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help

Not sure? Send /help for examples.
"""

DEFAULT_MENU_MESSAGE = """
📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Payment and Subscription Messages
SUBSCRIPTION_PROMPT = """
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

[Payment Link Here]

After payment, connect your Google Calendar and start extracting!
"""

PAYMENT_SUCCESS_MESSAGE = """
🎉 Welcome to Calendar Bot Premium!

Your subscription is now active. Let's connect your Google Calendar to get started.

Click the link below to connect your Google Calendar:
[OAuth Link Here]

After connecting, send me any calendar image and I'll extract the events for you!
"""

CALENDAR_CONNECTION_PROMPT = """
📅 Connect Your Google Calendar

To add events directly to your calendar, I need permission to access your Google Calendar.

🔗 Click here to connect: [OAuth Link]

✅ This is secure - I only get permission to add events
✅ You can disconnect anytime by using /disconnect
✅ Your calendar data stays private

After connecting, send me a calendar image to start extracting events!
"""

CALENDAR_CONNECTED_SUCCESS_MESSAGE = """
✅ Google Calendar connected successfully!

🎉 Your Google Calendar has been linked to the bot. You can now send calendar images and the extracted events will be automatically added to your calendar.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Status and Limit Messages
USAGE_WARNING_MESSAGE = """
⚠️ Usage Alert: You've used {current_usage}/{monthly_limit} extractions this month.

{remaining} extractions remaining (resets on {reset_date})
"""

MONTHLY_LIMIT_MESSAGE = """
📊 Monthly limit reached ({monthly_limit}/{monthly_limit})

Your limit resets on {reset_date}.
Want more extractions? Upgrade to our Annual plan for 75 extractions/month!

Use /status to see your account details.
"""

RATE_LIMIT_MESSAGE = """
⏰ Please wait 1 minute between requests

This helps keep the service fast for everyone. Try again in a moment!

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

DAILY_LIMIT_MESSAGE = """
📅 Daily limit reached ({daily_limit} requests)

Try again tomorrow! Your daily limit resets at midnight.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Processing and Confirmation Messages
PROCESSING_MESSAGE = """
🔄 Processing your calendar image...

This usually takes 5-10 seconds. Please wait!
"""

EVENTS_CONFIRMATION_TEMPLATE = """
✅ Found {event_count} events!

{formatted_events}

Ready to add all events? Reply 'YES' to confirm or 'NO' to cancel.
"""

SUCCESS_MESSAGE = """
🎉 Success! {event_count} events added to your Google Calendar.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

CANCEL_EVENTS_MESSAGE = """
👍 Events cancelled.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Account Management Messages
CALENDAR_DISCONNECTED_MESSAGE = """
✅ Google Calendar disconnected successfully.
Your subscription remains active.

📱 Ready to reconnect? Use /connect
📷 Or send a calendar image to get started

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

SUBSCRIPTION_CANCELLED_MESSAGE = """
✅ Subscription cancelled successfully.

✅ No future charges will occur
✅ Access continues until: {access_end_date}
✅ Calendar stays connected for easy reactivation

Miss us? Contact support to reactivate anytime!

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

ACCOUNT_STATUS_MESSAGE = """
📊 Your Account Status

💼 Plan: {subscription_plan}
📅 Usage: {monthly_usage}/{monthly_limit} this month
🗓️ Daily: {daily_usage}/{daily_limit} today
📆 Resets: {reset_date}
📱 Calendar: {calendar_status}
⏰ Expires: {expiry_date}

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Error and Help Messages
NO_EVENTS_FOUND_MESSAGE = """
❌ No events found in this image.

💡 Tips for better results:
• Make sure the image shows a clear calendar/schedule
• Include dates, times, and event names
• Avoid blurry or cropped images

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

PROCESSING_ERROR_MESSAGE = """
❌ Error processing image. Please try again.

💡 If this keeps happening:
• Check your image is clear and readable
• Try a different image format (JPG/PNG)
• Contact support if issues persist

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

CALENDAR_ERROR_MESSAGE = """
❌ Failed to add events to your calendar.

This might be because:
• Your calendar connection expired
• Google Calendar is temporarily unavailable

Try using /connect to reconnect your calendar.

📷 Send me a calendar photo to get started
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

HELP_MESSAGE = """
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
⚙️ Commands: /connect, /disconnect, /cancel, /status, /help
"""

# Utility functions for message formatting
def format_usage_warning(current_usage: int, monthly_limit: int, reset_date: str) -> str:
    """Format usage warning message with dynamic values"""
    remaining = monthly_limit - current_usage
    return USAGE_WARNING_MESSAGE.format(
        current_usage=current_usage,
        monthly_limit=monthly_limit,
        remaining=remaining,
        reset_date=reset_date
    )

def format_monthly_limit_message(monthly_limit: int, reset_date: str) -> str:
    """Format monthly limit reached message"""
    return MONTHLY_LIMIT_MESSAGE.format(
        monthly_limit=monthly_limit,
        reset_date=reset_date
    )

def format_daily_limit_message(daily_limit: int) -> str:
    """Format daily limit reached message"""
    return DAILY_LIMIT_MESSAGE.format(daily_limit=daily_limit)

def format_events_confirmation(event_count: int, formatted_events: str) -> str:
    """Format events confirmation message"""
    return EVENTS_CONFIRMATION_TEMPLATE.format(
        event_count=event_count,
        formatted_events=formatted_events
    )

def format_success_message(event_count: int) -> str:
    """Format success message"""
    return SUCCESS_MESSAGE.format(event_count=event_count)

def format_account_status(plan: str, monthly_usage: int, monthly_limit: int,
                         daily_usage: int, daily_limit: int, reset_date: str,
                         calendar_status: str, expiry_date: str) -> str:
    """Format account status message"""
    return ACCOUNT_STATUS_MESSAGE.format(
        subscription_plan=plan,
        monthly_usage=monthly_usage,
        monthly_limit=monthly_limit,
        daily_usage=daily_usage,
        daily_limit=daily_limit,
        reset_date=reset_date,
        calendar_status=calendar_status,
        expiry_date=expiry_date
    )

def format_subscription_cancelled(access_end_date: str) -> str:
    """Format subscription cancelled message"""
    return SUBSCRIPTION_CANCELLED_MESSAGE.format(access_end_date=access_end_date)
