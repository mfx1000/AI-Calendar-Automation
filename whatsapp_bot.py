import os
import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta
from fastapi import HTTPException
import requests
from database import db
from gemini_processor import gemini_processor
from google_calendar import calendar_manager
from payment_handler import payment_handler
from message_templates import *
import re

class WhatsAppBot:
    def __init__(self):
        self.verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")
        self.access_token = os.getenv("WHATSAPP_ACCESS_TOKEN")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
        self.base_url = f"https://graph.facebook.com/v18.0/{self.phone_number_id}"

        if not all([self.verify_token, self.access_token, self.phone_number_id]):
            raise ValueError("Missing required WhatsApp Business API environment variables")

    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """Verify webhook from WhatsApp"""
        if mode and token:
            if mode == "subscribe" and token == self.verify_token:
                return challenge
        return None

    async def process_message(self, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming WhatsApp message

        Args:
            message_data: WhatsApp webhook message data

        Returns:
            Dict with processing result
        """
        try:
            # Extract message details
            whatsapp_number = self._extract_whatsapp_number(message_data)
            message_text = self._extract_message_text(message_data)
            message_type = self._extract_message_type(message_data)

            if not whatsapp_number:
                return {"success": False, "error": "No WhatsApp number found"}

            # Get or create user
            user = await db.get_user_by_whatsapp(whatsapp_number)
            if not user:
                user = await db.create_user(whatsapp_number)
                # Send welcome message for new users
                await self.send_message(whatsapp_number, WELCOME_MESSAGE)
                return {"success": True, "message": "New user created and welcomed"}

            # Handle different message types
            if message_type == "image":
                return await self._handle_image_message(whatsapp_number, message_data, user)
            elif message_type == "text":
                return await self._handle_text_message(whatsapp_number, message_text, user)
            else:
                # Unknown message type - send welcome message
                await self.send_message(whatsapp_number, WELCOME_MESSAGE)
                return {"success": True, "message": "Unknown message type, sent welcome"}

        except Exception as e:
            print(f"Error processing message: {str(e)}")
            return {"success": False, "error": str(e)}

    def _extract_whatsapp_number(self, message_data: Dict[str, Any]) -> Optional[str]:
        """Extract WhatsApp number from message data"""
        try:
            return message_data["entry"][0]["changes"][0]["value"]["contacts"][0]["wa_id"]
        except (KeyError, IndexError):
            return None

    def _extract_message_text(self, message_data: Dict[str, Any]) -> Optional[str]:
        """Extract text content from message"""
        try:
            messages = message_data["entry"][0]["changes"][0]["value"]["messages"]
            for message in messages:
                if message["type"] == "text":
                    return message["text"]["body"]
        except (KeyError, IndexError):
            return None
        return None

    def _extract_message_type(self, message_data: Dict[str, Any]) -> str:
        """Extract message type from message data"""
        try:
            messages = message_data["entry"][0]["changes"][0]["value"]["messages"]
            for message in messages:
                if message["type"] == "image":
                    return "image"
                elif message["type"] == "text":
                    return "text"
        except (KeyError, IndexError):
            return "unknown"
        return "unknown"

    async def _handle_image_message(self, whatsapp_number: str, message_data: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming image message (calendar image)"""
        try:
            # Check subscription status
            if user["subscription_status"] != "active":
                # Send subscription prompt
                await self.send_message(whatsapp_number, SUBSCRIPTION_PROMPT)
                return {"success": True, "message": "Subscription required"}

            # Check usage limits
            if not await self._check_usage_limits(whatsapp_number, user):
                return {"success": True, "message": "Usage limits reached"}

            # Check rate limiting
            if not await self._check_rate_limit(whatsapp_number):
                await self.send_message(whatsapp_number, RATE_LIMIT_MESSAGE)
                return {"success": True, "message": "Rate limited"}

            # Check if calendar is connected
            calendar_tokens = await db.get_calendar_tokens(whatsapp_number)
            if not calendar_tokens:
                await self.send_message(whatsapp_number, CALENDAR_CONNECTION_PROMPT)
                return {"success": True, "message": "Calendar connection required"}

            # Send processing message
            await self.send_message(whatsapp_number, PROCESSING_MESSAGE)

            # Extract image URL and download
            image_url = self._extract_image_url(message_data)
            if not image_url:
                await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
                return {"success": False, "error": "Could not extract image"}

            image_data = await self._download_image(image_url)
            if not image_data:
                await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
                return {"success": False, "error": "Could not download image"}

            # Process image with Gemini
            processing_result = await gemini_processor.process_calendar_image(image_data, whatsapp_number)

            if not processing_result["success"] or not processing_result["events"]:
                await self.send_message(whatsapp_number, NO_EVENTS_FOUND_MESSAGE)
                await db.log_usage(whatsapp_number, 0, False, "No events found in image")
                return {"success": True, "message": "No events found"}

            # Format events for confirmation (simplified)
            formatted_events = self._format_events_for_display(processing_result["events"])

            # Send simple confirmation message
            confirmation_message = f"""
✅ Found {processing_result['event_count']} events!

{formatted_events}

Ready to add all events? Reply 'YES' to confirm or 'NO' to cancel.
"""
            await self.send_message(whatsapp_number, confirmation_message)

            # Store pending events for user confirmation
            # In a real implementation, you'd store this in a session/cache
            self.pending_events[whatsapp_number] = processing_result["events"]

            return {"success": True, "message": "Events extracted and confirmation sent"}

        except Exception as e:
            print(f"Error handling image message: {str(e)}")
            await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
            return {"success": False, "error": str(e)}

    async def _handle_text_message(self, whatsapp_number: str, message_text: str, user: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming text message"""
        try:
            message_text = message_text.strip().upper()

            # Handle commands
            if message_text == "HELP":
                await self.send_message(whatsapp_number, HELP_MESSAGE)
                return {"success": True, "message": "Help sent"}

            elif message_text == "STATUS":
                status_message = await self._get_account_status_message(user)
                await self.send_message(whatsapp_number, status_message)
                return {"success": True, "message": "Status sent"}

            elif message_text == "CONNECT":
                oauth_url = calendar_manager.create_oauth_flow(whatsapp_number)
                connection_message = CALENDAR_CONNECTION_PROMPT.replace("[OAuth Link]", oauth_url)
                await self.send_message(whatsapp_number, connection_message)
                return {"success": True, "message": "Calendar connection initiated"}

            elif message_text == "DISCONNECT":
                success = await calendar_manager.disconnect_calendar(whatsapp_number)
                if success:
                    await self.send_message(whatsapp_number, CALENDAR_DISCONNECTED_MESSAGE)
                else:
                    await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
                return {"success": True, "message": "Calendar disconnected"}

            elif message_text == "CANCEL":
                if user["subscription_status"] == "active":
                    cancel_result = await payment_handler.cancel_subscription(whatsapp_number)
                    if cancel_result["success"]:
                        end_date = user.get("subscription_end_date", "immediately")
                        cancel_message = format_subscription_cancelled(end_date)
                        await self.send_message(whatsapp_number, cancel_message)
                    else:
                        await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
                else:
                    await self.send_message(whatsapp_number, WELCOME_MESSAGE)
                return {"success": True, "message": "Subscription cancelled"}

            elif message_text == "YES":
                return await self._handle_confirmation_yes(whatsapp_number, user)

            elif message_text == "NO":
                return await self._handle_confirmation_no(whatsapp_number)

            else:
                # Check if it's a payment confirmation or other response
                if self._is_payment_confirmation(message_text):
                    await self.send_message(whatsapp_number, PAYMENT_SUCCESS_MESSAGE)
                    return {"success": True, "message": "Payment confirmation sent"}

                # Unknown command - send welcome
                await self.send_message(whatsapp_number, WELCOME_MESSAGE)
                return {"success": True, "message": "Unknown command, welcome sent"}

        except Exception as e:
            print(f"Error handling text message: {str(e)}")
            await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
            return {"success": False, "error": str(e)}

    async def _handle_confirmation_yes(self, whatsapp_number: str, user: Dict[str, Any]) -> Dict[str, Any]:
        """Handle user confirmation to add events"""
        try:
            # Get pending events (in real implementation, this would be from session/cache)
            pending_events = getattr(self, 'pending_events', {}).get(whatsapp_number)

            if not pending_events:
                await self.send_message(whatsapp_number, WELCOME_MESSAGE)
                return {"success": True, "message": "No pending events"}

            # Add events to calendar
            calendar_result = await calendar_manager.add_events_to_calendar(whatsapp_number, pending_events)

            if calendar_result["success"]:
                # Update usage
                await db.update_user_usage(whatsapp_number)
                await db.update_user_usage(whatsapp_number, "daily")

                # Log usage
                await db.log_usage(whatsapp_number, len(pending_events), True)

                # Send success message
                success_message = format_success_message(calendar_result["events_added"])
                await self.send_message(whatsapp_number, success_message)

                # Clear pending events
                if hasattr(self, 'pending_events'):
                    self.pending_events.pop(whatsapp_number, None)

                return {"success": True, "message": "Events added to calendar"}
            else:
                await self.send_message(whatsapp_number, CALENDAR_ERROR_MESSAGE)
                await db.log_usage(whatsapp_number, 0, False, calendar_result.get("error", "Calendar error"))
                return {"success": False, "error": "Failed to add events to calendar"}

        except Exception as e:
            print(f"Error handling confirmation: {str(e)}")
            await self.send_message(whatsapp_number, PROCESSING_ERROR_MESSAGE)
            return {"success": False, "error": str(e)}

    async def _handle_confirmation_no(self, whatsapp_number: str) -> Dict[str, Any]:
        """Handle user rejection to add events"""
        await self.send_message(whatsapp_number, CANCEL_EVENTS_MESSAGE)

        # Clear pending events
        if hasattr(self, 'pending_events'):
            self.pending_events.pop(whatsapp_number, None)

        return {"success": True, "message": "Events cancelled"}

    def _is_payment_confirmation(self, message_text: str) -> bool:
        """Check if message is a payment confirmation"""
        payment_keywords = ["PAID", "PAYMENT", "SUBSCRIBED", "SUCCESS", "THANK YOU"]
        return any(keyword in message_text for keyword in payment_keywords)

    async def _check_usage_limits(self, whatsapp_number: str, user: Dict[str, Any]) -> bool:
        """Check if user has reached usage limits"""
        try:
            # Check monthly limit
            if user["monthly_usage"] >= user["monthly_limit"]:
                reset_date = self._get_monthly_reset_date()
                limit_message = format_monthly_limit_message(user["monthly_limit"], reset_date)
                await self.send_message(whatsapp_number, limit_message)
                return False

            # Check daily limit
            if user["daily_usage"] >= user["daily_limit"]:
                limit_message = format_daily_limit_message(user["daily_limit"])
                await self.send_message(whatsapp_number, limit_message)
                return False

            return True

        except Exception as e:
            print(f"Error checking usage limits: {str(e)}")
            return False

    async def _check_rate_limit(self, whatsapp_number: str) -> bool:
        """Check rate limiting (1 request per minute)"""
        # In a real implementation, you'd check a cache/database for recent requests
        # For now, we'll skip this to avoid complexity
        return True

    def _extract_image_url(self, message_data: Dict[str, Any]) -> Optional[str]:
        """Extract image URL from WhatsApp message"""
        try:
            messages = message_data["entry"][0]["changes"][0]["value"]["messages"]
            for message in messages:
                if message["type"] == "image":
                    media_id = message["image"]["id"]
                    return self._get_media_url(media_id)
        except (KeyError, IndexError):
            return None
        return None

    def _get_media_url(self, media_id: str) -> Optional[str]:
        """Get media URL from WhatsApp API"""
        try:
            headers = {"Authorization": f"Bearer {self.access_token}"}
            response = requests.get(f"{self.base_url}/media/{media_id}", headers=headers)

            if response.status_code == 200:
                return response.json().get("url")
            return None
        except Exception:
            return None

    async def _download_image(self, image_url: str) -> Optional[bytes]:
        """Download image from WhatsApp media URL"""
        try:
            headers = {"Authorization": f"Bearer {self.access_token}"}
            response = requests.get(image_url, headers=headers)

            if response.status_code == 200:
                return response.content
            return None
        except Exception:
            return None

    async def _get_account_status_message(self, user: Dict[str, Any]) -> str:
        """Generate account status message"""
        try:
            # Get calendar status
            calendar_tokens = await db.get_calendar_tokens(user["whatsapp_number"])
            calendar_status = "Connected" if calendar_tokens else "Not Connected"

            # Get subscription details
            subscription_plan = user.get("subscription_plan", "None")
            monthly_usage = user.get("monthly_usage", 0)
            monthly_limit = user.get("monthly_limit", 0)
            daily_usage = user.get("daily_usage", 0)
            daily_limit = user.get("daily_limit", 0)

            # Calculate reset date
            reset_date = self._get_monthly_reset_date()
            expiry_date = user.get("subscription_end_date", "N/A")

            return format_account_status(
                subscription_plan, monthly_usage, monthly_limit,
                daily_usage, daily_limit, reset_date, calendar_status, expiry_date
            )

        except Exception as e:
            print(f"Error generating status message: {str(e)}")
            return ACCOUNT_STATUS_MESSAGE.format(
                subscription_plan="Unknown",
                monthly_usage=0,
                monthly_limit=0,
                daily_usage=0,
                daily_limit=0,
                reset_date="Unknown",
                calendar_status="Unknown",
                expiry_date="Unknown"
            )

    def _get_monthly_reset_date(self) -> str:
        """Get monthly reset date"""
        from datetime import datetime, timedelta
        today = datetime.utcnow()
        # Get last day of current month
        if today.month == 12:
            reset_date = today.replace(year=today.year + 1, month=1, day=1)
        else:
            reset_date = today.replace(month=today.month + 1, day=1)
        return reset_date.strftime("%B %d, %Y")

    def _format_events_for_display(self, events: List[Dict[str, Any]]) -> str:
        """Format events for user-friendly display in WhatsApp"""
        if not events:
            return "No events found."

        today = date.today()

        # Group events by week
        this_week_events = []
        next_week_events = []

        for event in events:
            event_date = datetime.strptime(event["date"], "%Y-%m-%d").date()
            if event_date <= today + timedelta(days=(6 - today.weekday())):
                this_week_events.append(event)
            else:
                next_week_events.append(event)

        formatted = []

        # Format this week events
        if this_week_events:
            formatted.append("This week:")
            for event in this_week_events:
                event_date = datetime.strptime(event["date"], "%Y-%m-%d").date()
                if event_date == today:
                    date_str = "Today"
                else:
                    date_str = event_date.strftime("%A %B %d")

                # Format time display with duration
                start_obj = datetime.strptime(event["start_time"], "%H:%M")
                start_display = start_obj.strftime("%I:%M %p").lstrip('0')

                if event.get("end_time"):
                    end_obj = datetime.strptime(event["end_time"], "%H:%M")
                    end_display = end_obj.strftime("%I:%M %p").lstrip('0')
                    time_display = f"{start_display}-{end_display}"
                else:
                    time_display = start_display

                formatted.append(f"📚 {event['title']} - {date_str}, {time_display}")

        # Format next week events
        if next_week_events:
            formatted.append("\nNext week (carried over):")
            for event in next_week_events:
                event_date = datetime.strptime(event["date"], "%Y-%m-%d").date()
                date_str = event_date.strftime("%A %B %d")

                # Format time display
                start_obj = datetime.strptime(event["start_time"], "%H:%M")
                start_display = start_obj.strftime("%I:%M %p").lstrip('0')

                if event.get("end_time"):
                    end_obj = datetime.strptime(event["end_time"], "%H:%M")
                    end_display = end_obj.strftime("%I:%M %p").lstrip('0')
                    time_display = f"{start_display}-{end_display}"
                else:
                    time_display = start_display

                formatted.append(f"📚 {event['title']} - {date_str}, {time_display}")

        return "\n".join(formatted)

    async def send_message(self, to: str, message: str) -> bool:
        """Send WhatsApp message"""
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }

            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": message}
            }

            response = requests.post(
                f"{self.base_url}/messages",
                headers=headers,
                json=payload
            )

            return response.status_code == 200

        except Exception as e:
            print(f"Error sending message: {str(e)}")
            return False

    # Initialize pending events storage (in production, use Redis or similar)
    def __init_pending_events(self):
        if not hasattr(self, 'pending_events'):
            self.pending_events = {}

# Global bot instance
whatsapp_bot = WhatsAppBot()
