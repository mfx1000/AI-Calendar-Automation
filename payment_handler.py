import os
import json
import hmac
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv
from database import get_db_instance

# Load environment variables FIRST
load_dotenv()

class PolarPaymentHandler:
    def __init__(self):
        self.access_token = os.getenv("POLAR_ACCESS_TOKEN")
        self.webhook_secret = os.getenv("POLAR_WEBHOOK_SECRET")
        self.api_base_url = "https://api.polar.sh/v1"  # Production API

        print("🔧 Polar.sh Payment Handler initialized (Production):")
        print(f"   API Base URL: {self.api_base_url}")

        if not all([self.access_token, self.webhook_secret]):
            raise ValueError("Missing required Polar.sh environment variables")

        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        # Telegram bot token for sending messages
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.telegram_bot = None
        if self.telegram_bot_token:
            try:
                from telegram import Bot
                self.telegram_bot = Bot(token=self.telegram_bot_token)
            except ImportError:
                print("⚠️  Telegram Bot library not available - payment success messages disabled")

    def create_payment_link(self, user_identifier: str, plan_type: str, platform: str = "telegram") -> Dict[str, Any]:
        """
        Create a Polar.sh payment link for subscription using pre-configured products

        Args:
            user_identifier: User's identifier (WhatsApp number or Telegram ID)
            plan_type: "monthly" or "annual"
            platform: "whatsapp" or "telegram"

        Returns:
            Dict with payment link and metadata
        """
        try:
            print(f"🔧 PAYMENT_HANDLER: Starting payment link creation for {user_identifier} ({platform}) - plan: {plan_type}")

            # Debug environment variables
            monthly_env = os.getenv("POLAR_MONTHLY_PRODUCT_ID")
            annual_env = os.getenv("POLAR_ANNUAL_PRODUCT_ID")
            print(f"🔍 PAYMENT_HANDLER: Environment variables check:")
            print(f"   POLAR_MONTHLY_PRODUCT_ID: {'✅ Set' if monthly_env else '❌ Not set'} ({monthly_env})")
            print(f"   POLAR_ANNUAL_PRODUCT_ID: {'✅ Set' if annual_env else '❌ Not set'} ({annual_env})")

            # Use pre-configured product IDs instead of creating new products
            # For production, use the actual UUIDs from Polar.sh dashboard
            PRODUCT_IDS = {
                "monthly": monthly_env or "7ca526b9-2d2a-4706-a4e5-6323292715ef",  # Actual monthly product UUID
                "annual": annual_env or "9eaa35be-e667-4a3c-8be1-211edbdb2500"     # Actual annual product UUID
            }

            if plan_type not in PRODUCT_IDS:
                print(f"❌ PAYMENT_HANDLER: Invalid plan type: {plan_type}")
                return {"success": False, "error": "Invalid plan type"}

            product_id = PRODUCT_IDS[plan_type]

            # Log product ID being used (for debugging)
            print(f"💳 PAYMENT_HANDLER: Creating payment link for {plan_type} plan using product ID: {product_id}")

            # Note: We no longer block placeholder IDs - let Polar.sh API handle validation
            # This allows for graceful error handling and better debugging

            # Create payment link with platform-specific metadata
            metadata = {
                "user_identifier": user_identifier,
                "plan_type": plan_type,
                "platform": platform,
                "bot_type": "calendar_bot"
            }

            # For backward compatibility, include whatsapp_number if it's a WhatsApp user
            if platform == "whatsapp":
                metadata["whatsapp_number"] = user_identifier
            elif platform == "telegram":
                metadata["telegram_id"] = user_identifier

            payment_link_data = {
                "product_id": product_id,
                "label": f"Calendar Bot {plan_type.title()} Subscription",
                "success_url": "https://t.me/pic2calendar_bot",
                "metadata": metadata,
                "allow_discount_codes": False
            }

            print(f"📡 PAYMENT_HANDLER: Making API request to Polar.sh for checkout creation")
            link_response = requests.post(
                f"{self.api_base_url}/checkouts",
                headers=self.headers,
                json=payment_link_data
            )

            print(f"📊 PAYMENT_HANDLER: Polar.sh API response status: {link_response.status_code}")

            if link_response.status_code != 201:
                print(f"❌ PAYMENT_HANDLER: Failed to create checkout - Status: {link_response.status_code}, Response: {link_response.text}")
                return {"success": False, "error": f"Failed to create checkout: {link_response.text}"}

            checkout = link_response.json()
            print(f"✅ PAYMENT_HANDLER: Checkout created successfully - ID: {checkout.get('id', 'N/A')}")

            result = {
                "success": True,
                "payment_link": checkout["url"],
                "checkout_id": checkout["id"],
                "amount": 10.0 if plan_type == "monthly" else 100.0,  # Based on your product prices
                "currency": "USD",
                "plan_type": plan_type,
                "platform": platform
            }

            print(f"🎉 PAYMENT_HANDLER: Payment link creation completed successfully")
            return result

        except Exception as e:
            print(f"💥 PAYMENT_HANDLER: Exception occurred: {str(e)}")
            import traceback
            traceback.print_exc()
            return {"success": False, "error": str(e)}

    def verify_webhook_signature(self, payload: str, signature: str) -> bool:
        """Verify webhook signature from Polar.sh"""
        try:
            expected_signature = hmac.new(
                self.webhook_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()

            return hmac.compare_digest(f"sha256={expected_signature}", signature)
        except Exception:
            return False

    async def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process webhook from Polar.sh

        Args:
            webhook_data: Webhook payload from Polar.sh

        Returns:
            Dict with processing result
        """
        try:
            event_type = webhook_data.get("type")
            event_data = webhook_data.get("data", {})

            if event_type == "order.paid":  # Payment succeeded
                return await self._handle_payment_success(event_data)
            elif event_type == "order.refunded":  # Payment failed/refunded
                return await self._handle_payment_failed(event_data)
            elif event_type == "subscription.created":
                return await self._handle_subscription_created(event_data)
            elif event_type == "subscription.updated":
                return await self._handle_subscription_updated(event_data)
            elif event_type == "subscription.active":
                return await self._handle_subscription_activated(event_data)
            elif event_type == "subscription.canceled":  # Note: "canceled" not "cancelled"
                return await self._handle_subscription_cancelled(event_data)
            else:
                return {"success": True, "message": f"Unhandled event type: {event_type}"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _handle_payment_success(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle successful payment webhook"""
        try:
            metadata = payment_data.get("metadata", {})
            platform = metadata.get("platform", "whatsapp")  # Default to whatsapp for backward compatibility
            user_identifier = metadata.get("user_identifier")

            # Support legacy metadata structure
            if not user_identifier:
                if platform == "whatsapp":
                    user_identifier = metadata.get("whatsapp_number")
                elif platform == "telegram":
                    user_identifier = metadata.get("telegram_id")

            if not user_identifier:
                return {"success": False, "error": "No user identifier in payment metadata"}

            # Get database instance
            db_instance = get_db_instance()

            # Get user or create if doesn't exist
            if platform == "whatsapp":
                user = await db_instance.get_user_by_whatsapp(user_identifier)
                if not user:
                    user = await db_instance.create_user(user_identifier, platform)
            elif platform == "telegram":
                user = await db_instance.get_user_by_telegram(user_identifier)
                if not user:
                    user = await db_instance.create_user(user_identifier, platform)
            else:
                return {"success": False, "error": f"Unsupported platform: {platform}"}

            # Update subscription based on plan type
            plan_type = metadata.get("plan_type", "monthly")

            subscription_data = {
                "subscription_status": "active",
                "subscription_plan": plan_type,
                "polar_customer_id": payment_data.get("customer_id"),
                "polar_subscription_id": payment_data.get("subscription_id", payment_data.get("id")),
                "subscription_start_date": datetime.utcnow().isoformat()
            }

            # Set limits based on plan
            if plan_type == "monthly":
                subscription_data.update({
                    "monthly_limit": 50,
                    "daily_limit": 10
                })
            elif plan_type == "annual":
                subscription_data.update({
                    "monthly_limit": 75,
                    "daily_limit": 15
                })

            # Calculate subscription end date
            if plan_type == "monthly":
                subscription_data["subscription_end_date"] = (
                    datetime.utcnow() + timedelta(days=30)
                ).isoformat()
            else:  # annual
                subscription_data["subscription_end_date"] = (
                    datetime.utcnow() + timedelta(days=365)
                ).isoformat()

            # Update user subscription
            success = await db_instance.update_user_subscription(user_identifier, subscription_data)

            if success:
                # Send success message via appropriate platform
                await self._send_payment_success_message(platform, user_identifier, plan_type)

                return {
                    "success": True,
                    "message": f"Subscription activated for {user_identifier}",
                    "plan_type": plan_type,
                    "platform": platform,
                    "user_identifier": user_identifier
                }
            else:
                return {"success": False, "error": "Failed to update user subscription"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _send_payment_success_message(self, platform: str, user_identifier: str, plan_type: str):
        """Send payment success message to user"""
        try:
            if platform == "telegram" and self.telegram_bot:
                # Extract numeric user ID from telegram identifier
                chat_id = user_identifier.replace('tg_', '')

                success_message = f"""🎉 Payment Successful!

✅ Your {plan_type.title()} subscription is now active!

📊 Plan Details:
• {plan_type.title()} Plan - ${'10' if plan_type == 'monthly' else '100'}/{'month' if plan_type == 'monthly' else 'year'}
• {'50' if plan_type == 'monthly' else '75'} extractions per month
• {'10' if plan_type == 'monthly' else '15'} requests per day

📷 You can now send calendar images to extract events
⚙️ Use /connect to link your Google Calendar
📊 Use /status to check your usage

🚀 Ready to get started? Send me a calendar photo!"""

                try:
                    await self.telegram_bot.send_message(
                        chat_id=chat_id,
                        text=success_message,
                        disable_web_page_preview=True
                    )
                    print(f"✅ Payment success message sent to Telegram user {user_identifier}")
                except Exception as e:
                    print(f"⚠️  Failed to send Telegram success message: {e}")

            # For WhatsApp, you would implement WhatsApp message sending here
            elif platform == "whatsapp":
                print(f"📱 WhatsApp payment success notification for {user_identifier} (not implemented yet)")

        except Exception as e:
            print(f"❌ Error sending payment success message: {e}")

    async def _handle_payment_failed(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle failed payment webhook"""
        try:
            metadata = payment_data.get("metadata", {})
            whatsapp_number = metadata.get("whatsapp_number")

            # Log the failed payment
            await db_instance.log_usage(
                whatsapp_number,
                0,
                False,
                f"Payment failed: {payment_data.get('failure_reason', 'Unknown reason')}"
            )

            return {
                "success": True,
                "message": f"Payment failed for {whatsapp_number}",
                "whatsapp_number": whatsapp_number
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _handle_subscription_created(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription created webhook"""
        try:
            # This is typically handled by payment success, but we can log it
            customer_id = subscription_data.get("customer_id")
            subscription_id = subscription_data.get("id")

            return {
                "success": True,
                "message": f"Subscription created: {subscription_id} for customer {customer_id}"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _handle_subscription_updated(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription updated webhook"""
        try:
            subscription_id = subscription_data.get("id")
            status = subscription_data.get("status")

            # Find user by subscription ID and update status
            # This would require a query to find user by polar_subscription_id
            # For now, we'll just log the update

            return {
                "success": True,
                "message": f"Subscription {subscription_id} updated to status: {status}"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _handle_subscription_activated(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription activated webhook"""
        try:
            subscription_id = subscription_data.get("id")
            customer_id = subscription_data.get("customer_id")

            # Find user by customer ID and ensure they're marked as active
            # This is typically redundant with order.paid, but good to have as backup

            return {
                "success": True,
                "message": f"Subscription activated: {subscription_id} for customer {customer_id}"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _handle_subscription_cancelled(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription cancelled webhook"""
        try:
            subscription_id = subscription_data.get("id")

            # Find user by subscription ID and cancel
            # This would require a query to find user by polar_subscription_id
            # For now, we'll implement a basic approach

            return {
                "success": True,
                "message": f"Subscription {subscription_id} cancelled"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def cancel_subscription(self, user_identifier: str, platform: str = "telegram") -> Dict[str, Any]:
        """Cancel user subscription with graceful error handling"""
        try:
            # Get database instance
            db_instance = get_db_instance()

            # Get user by platform
            if platform == "whatsapp":
                user = await db_instance.get_user_by_whatsapp(user_identifier)
            elif platform == "telegram":
                user = await db_instance.get_user_by_telegram(user_identifier)
            else:
                return {"success": False, "error": f"Unsupported platform: {platform}"}

            if not user:
                return {"success": False, "error": "User not found"}

            if user.get("subscription_status") != "active":
                return {"success": False, "error": "No active subscription found"}

            # Check if we have the required Polar.sh data
            customer_id = user.get("polar_customer_id")
            subscription_id = user.get("polar_subscription_id")

            if not customer_id:
                # No customer ID - this might be a legacy user or environment mismatch
                return {
                    "success": False,
                    "error": "Customer data not found. Please contact support.",
                    "needs_support": True
                }

            print(f"🔍 Attempting to create customer portal for customer: {customer_id}")

            # Try to get customer portal URL
            portal_response = requests.post(
                f"{self.api_base_url}/customer-portal",
                headers=self.headers,
                json={
                    "customer_id": customer_id,
                    "return_url": "https://t.me/your_bot_username"
                }
            )

            print(f"📊 Portal API response: {portal_response.status_code}")

            if portal_response.status_code == 200:
                portal_data = portal_response.json()
                portal_url = portal_data.get("url")

                if portal_url:
                    print(f"✅ Customer portal created: {portal_url}")
                    return {
                        "success": True,
                        "message": "Customer portal URL generated for subscription management",
                        "portal_url": portal_url,
                        "instructions": "User should visit the portal URL to manage their subscription"
                    }
                else:
                    print("❌ Portal URL not found in response")
                    return {"success": False, "error": "Failed to generate portal URL"}

            elif portal_response.status_code == 404:
                # Customer not found - likely environment mismatch
                print("❌ Customer not found (404) - possible environment mismatch")
                return {
                    "success": False,
                    "error": "Subscription data not found. This may be due to an environment issue.",
                    "environment_issue": True,
                    "suggestion": "Please contact support with your user ID for manual cancellation"
                }

            elif portal_response.status_code == 401:
                # Authentication issue
                print("❌ Authentication failed (401)")
                return {
                    "success": False,
                    "error": "Authentication failed. Please try again later.",
                    "auth_issue": True
                }

            else:
                # Other API error
                error_text = portal_response.text
                print(f"❌ Portal API error: {portal_response.status_code} - {error_text}")

                # Try direct cancellation as fallback
                if subscription_id:
                    print("🔄 Attempting direct cancellation as fallback...")
                    cancel_response = requests.post(
                        f"{self.api_base_url}/subscriptions/{subscription_id}/cancel",
                        headers=self.headers
                    )

                    if cancel_response.status_code in [200, 201]:
                        # Update local database
                        success = await db_instance.cancel_subscription(user_identifier)
                        if success:
                            return {
                                "success": True,
                                "message": "Subscription cancelled successfully",
                                "direct_cancel": True
                            }
                        else:
                            return {"success": False, "error": "Failed to update local database"}

                return {
                    "success": False,
                    "error": f"Failed to create customer portal: {error_text}",
                    "api_error": True
                }

        except Exception as e:
            error_msg = str(e)
            print(f"❌ Cancellation error: {error_msg}")
            return {
                "success": False,
                "error": f"An error occurred: {error_msg}",
                "unexpected_error": True
            }

    async def get_subscription_status(self, user_identifier: str, platform: str = "telegram") -> Optional[Dict[str, Any]]:
        """Get subscription status from Polar.sh"""
        try:
            # Get database instance
            db_instance = get_db_instance()

            # Get user by platform
            if platform == "whatsapp":
                user = await db_instance.get_user_by_whatsapp(user_identifier)
            elif platform == "telegram":
                user = await db_instance.get_user_by_telegram(user_identifier)
            else:
                return None

            if not user or not user.get("polar_subscription_id"):
                return None

            response = requests.get(
                f"{self.api_base_url}/subscriptions/{user['polar_subscription_id']}",
                headers=self.headers
            )

            if response.status_code == 200:
                return response.json()
            else:
                return None

        except Exception as e:
            print(f"Error getting subscription status: {str(e)}")
            return None

# Global payment handler instance - lazily initialized
payment_handler = None

def get_payment_handler_instance():
    """Get the global payment handler instance, creating it if necessary"""
    global payment_handler
    if payment_handler is None:
        payment_handler = PolarPaymentHandler()
    return payment_handler
