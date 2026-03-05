import firebase_admin
from firebase_admin import credentials, firestore
from typing import Optional, Dict, Any
from datetime import datetime, date
import json
from cryptography.fernet import Fernet
import os

class DatabaseManager:
    def __init__(self):
        self.encryption_key = os.getenv("ENCRYPTION_KEY")
        self.firebase_credentials_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
        self.firebase_project_id = os.getenv("FIREBASE_PROJECT_ID")
        self.db = None
        self.cipher = None
        self._initialized = False

        # Always defer initialization to avoid module-level errors
        # We'll initialize lazily when first needed

    def _initialize(self):
        """Initialize database components lazily"""
        if self._initialized:
            print(f"🔄 Database already initialized, skipping...")
            return

        print(f"🚀 Starting database initialization...")

        if not self.encryption_key:
            print(f"❌ Missing ENCRYPTION_KEY environment variable")
            raise ValueError("ENCRYPTION_KEY environment variable is required for database initialization")

        print(f"🔑 Encryption key available: {bool(self.encryption_key)}")

        # Initialize Firebase if not already initialized
        if not firebase_admin._apps:
            print(f"🔥 Initializing Firebase...")
            print(f"   Credentials path: {self.firebase_credentials_path}")
            print(f"   Project ID: {self.firebase_project_id}")
            print(f"   Private key available: {bool(os.getenv('FIREBASE_PRIVATE_KEY'))}")

            try:
                if self.firebase_credentials_path and os.path.exists(self.firebase_credentials_path):
                    # Use service account key file
                    print(f"✅ Using service account key file: {self.firebase_credentials_path}")
                    cred = credentials.Certificate(self.firebase_credentials_path)
                    firebase_admin.initialize_app(cred)
                    print(f"✅ Firebase initialized with service account key file")
                elif self.firebase_project_id and os.getenv("FIREBASE_PRIVATE_KEY"):
                    # Use environment variables
                    print(f"✅ Using environment variables for project: {self.firebase_project_id}")
                    private_key = os.getenv("FIREBASE_PRIVATE_KEY")
                    # Handle both escaped and unescaped private keys
                    if '\\n' in private_key:
                        private_key = private_key.replace('\\n', '\n')
                    elif '\\\\n' in private_key:
                        private_key = private_key.replace('\\\\n', '\n')

                    cred = credentials.Certificate({
                        "type": "service_account",
                        "project_id": self.firebase_project_id,
                        "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID"),
                        "private_key": private_key,
                        "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
                        "client_id": os.getenv("FIREBASE_CLIENT_ID"),
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs"
                    })
                    firebase_admin.initialize_app(cred)
                    print(f"✅ Firebase initialized with environment variables")
                else:
                    # Use default credentials (for Google Cloud environments)
                    print(f"⚠️ Using default credentials (Google Cloud environment)")
                    try:
                        firebase_admin.initialize_app()
                        print(f"✅ Firebase initialized with default credentials")
                    except Exception as e:
                        print(f"❌ Failed to initialize Firebase with default credentials: {e}")
                        raise ValueError("Firebase initialization failed. Please check your credentials.")
            except Exception as e:
                print(f"❌ Firebase initialization failed: {e}")
                import traceback
                traceback.print_exc()
                raise ValueError(f"Firebase initialization failed: {e}")

        # Initialize Firestore client
        try:
            print(f"🔗 Creating Firestore client...")
            self.db = firestore.client()
            print(f"✅ Firestore client created successfully")
        except Exception as e:
            print(f"❌ Failed to create Firestore client: {e}")
            import traceback
            traceback.print_exc()
            raise ValueError(f"Firestore client creation failed: {e}")

        # Initialize encryption cipher
        try:
            print(f"🔐 Initializing encryption cipher...")
            self.cipher = Fernet(self.encryption_key.encode())
            print(f"✅ Encryption cipher initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize encryption cipher: {e}")
            import traceback
            traceback.print_exc()
            raise ValueError(f"Encryption cipher initialization failed: {e}")

        self._initialized = True
        print(f"✅ Database manager initialized successfully - ready for use!")

    def encrypt_token(self, token: str) -> str:
        """Encrypt OAuth tokens before storing in database"""
        if not self._initialized:
            self._initialize()
        return self.cipher.encrypt(token.encode()).decode()

    def decrypt_token(self, encrypted_token: str) -> str:
        """Decrypt OAuth tokens when retrieving from database"""
        if not self._initialized:
            self._initialize()
        return self.cipher.decrypt(encrypted_token.encode()).decode()

    # User Management
    async def create_user(self, identifier: str, platform: str = "whatsapp") -> Dict[str, Any]:
        """Create a new user"""
        if not self._initialized:
            self._initialize()

        user_data = {
            "identifier": identifier,
            "platform": platform,  # "whatsapp" or "telegram"
            "whatsapp_number": identifier if platform == "whatsapp" else None,
            "telegram_id": identifier if platform == "telegram" else None,
            "subscription_status": "inactive",
            "subscription_plan": None,
            "monthly_usage": 0,
            "daily_usage": 0,
            "monthly_limit": 0,
            "daily_limit": 0,
            "subscription_start_date": None,
            "subscription_end_date": None,
            "polar_customer_id": None,
            "polar_subscription_id": None,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }

        try:
            # Use identifier as document ID (clean it for Firebase)
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('users').document(doc_id)
            doc_ref.set(user_data)
            return user_data
        except Exception as e:
            print(f"Error creating user: {e}")
            return None

    async def get_user_by_whatsapp(self, whatsapp_number: str) -> Optional[Dict[str, Any]]:
        """Get user by WhatsApp number"""
        if not self._initialized:
            self._initialize()

        try:
            doc_id = whatsapp_number.replace('+', '').replace('-', '').replace(' ', '')
            doc_ref = self.db.collection('users').document(doc_id)
            doc = doc_ref.get()

            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            print(f"Error getting user: {e}")
            return None

    async def get_user_by_telegram(self, telegram_id: str) -> Optional[Dict[str, Any]]:
        """Get user by Telegram ID"""
        if not self._initialized:
            self._initialize()

        try:
            # Handle both formats: "123456789" and "tg_123456789"
            clean_id = telegram_id.replace('tg_', '')
            doc_ref = self.db.collection('users').document(clean_id)
            doc = doc_ref.get()

            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            print(f"Error getting user by telegram: {e}")
            return None

    async def get_user_by_identifier(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Get user by identifier (works for both WhatsApp and Telegram)"""
        try:
            # Try to get by WhatsApp first
            user = await self.get_user_by_whatsapp(identifier)
            if user:
                return user

            # Try to get by Telegram
            user = await self.get_user_by_telegram(identifier)
            if user:
                return user

            return None
        except Exception as e:
            print(f"Error getting user by identifier: {e}")
            return None

    async def update_user_subscription(self, identifier: str, subscription_data: Dict[str, Any]) -> bool:
        """Update user subscription information with proper limits"""
        if not self._initialized:
            self._initialize()

        try:
            # Set limits based on plan type
            plan = subscription_data.get("subscription_plan")
            if plan == "monthly":
                subscription_data["monthly_limit"] = 50
                subscription_data["daily_limit"] = 10
            elif plan == "annual":
                subscription_data["monthly_limit"] = 75
                subscription_data["daily_limit"] = 15

            # Handle both WhatsApp and Telegram identifiers
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            subscription_data["updated_at"] = datetime.utcnow().isoformat()

            doc_ref = self.db.collection('users').document(doc_id)
            doc_ref.update(subscription_data)
            return True
        except Exception as e:
            print(f"Error updating user subscription: {e}")
            return False

    async def update_user_usage(self, identifier: str, usage_type: str = "monthly") -> bool:
        """Update user usage count for any identifier (WhatsApp or Telegram)"""
        try:
            # Get user by identifier (works for both WhatsApp and Telegram)
            user = await self.get_user_by_identifier(identifier)
            if not user:
                print(f"❌ User not found for identifier: {identifier}")
                return False

            # Create document ID (clean it for Firebase)
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('users').document(doc_id)

            if usage_type == "monthly":
                new_usage = user["monthly_usage"] + 1
                doc_ref.update({
                    "monthly_usage": new_usage,
                    "updated_at": datetime.utcnow().isoformat()
                })
                print(f"✅ Updated monthly usage for {identifier}: {user['monthly_usage']} -> {new_usage}")
            elif usage_type == "daily":
                new_usage = user["daily_usage"] + 1
                doc_ref.update({
                    "daily_usage": new_usage,
                    "updated_at": datetime.utcnow().isoformat()
                })
                print(f"✅ Updated daily usage for {identifier}: {user['daily_usage']} -> {new_usage}")
            return True
        except Exception as e:
            print(f"❌ Error updating user usage for {identifier}: {e}")
            return False

    async def reset_usage_counts(self, identifier: str, reset_type: str = "daily") -> bool:
        """Reset usage counts for any identifier (WhatsApp or Telegram)"""
        if not self._initialized:
            self._initialize()

        try:
            # Create document ID (clean it for Firebase)
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('users').document(doc_id)

            if reset_type == "daily":
                # Only reset daily usage
                doc_ref.update({
                    "daily_usage": 0,
                    "updated_at": datetime.utcnow().isoformat()
                })
                print(f"✅ Reset daily usage for {identifier}")
            elif reset_type == "monthly":
                # Reset both monthly and daily usage (for new billing cycle)
                doc_ref.update({
                    "monthly_usage": 0,
                    "daily_usage": 0,
                    "updated_at": datetime.utcnow().isoformat()
                })
                print(f"✅ Reset monthly usage for {identifier}")
            else:
                # Reset both by default
                doc_ref.update({
                    "monthly_usage": 0,
                    "daily_usage": 0,
                    "updated_at": datetime.utcnow().isoformat()
                })
                print(f"✅ Reset all usage counts for {identifier}")

            return True
        except Exception as e:
            print(f"❌ Error resetting usage counts for {identifier}: {e}")
            return False

    async def cancel_subscription(self, whatsapp_number: str) -> bool:
        """Cancel user subscription"""
        if not self._initialized:
            self._initialize()

        try:
            doc_id = whatsapp_number.replace('+', '').replace('-', '').replace(' ', '')
            doc_ref = self.db.collection('users').document(doc_id)
            doc_ref.update({
                "subscription_status": "cancelled",
                "updated_at": datetime.utcnow().isoformat()
            })
            return True
        except Exception as e:
            print(f"Error canceling subscription: {e}")
            return False

    # Calendar Management
    async def connect_calendar(self, identifier: str, google_tokens: Dict[str, Any]) -> bool:
        """Store encrypted Google OAuth tokens"""
        if not self._initialized:
            self._initialize()

        try:
            encrypted_access_token = self.encrypt_token(google_tokens["access_token"])
            encrypted_refresh_token = self.encrypt_token(google_tokens["refresh_token"]) if google_tokens.get("refresh_token") else None

            calendar_data = {
                "identifier": identifier,
                "google_access_token": encrypted_access_token,
                "google_refresh_token": encrypted_refresh_token,
                "google_token_expiry": google_tokens.get("expiry"),
                "calendar_connected": True,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }

            # Handle both WhatsApp and Telegram identifiers
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('user_calendars').document(doc_id)
            doc_ref.set(calendar_data)
            return True
        except Exception as e:
            print(f"Error connecting calendar: {e}")
            return False

    async def get_calendar_tokens(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Get decrypted Google OAuth tokens"""
        if not self._initialized:
            self._initialize()

        try:
            # Handle both WhatsApp and Telegram identifiers
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            print(f"🔍 Getting calendar tokens for identifier: {identifier}")
            print(f"   Cleaned doc_id: {doc_id}")

            doc_ref = self.db.collection('user_calendars').document(doc_id)
            doc = doc_ref.get()

            if not doc.exists:
                print(f"❌ Document does not exist in database")
                return None

            calendar_data = doc.to_dict()
            print(f"📄 Document exists, calendar_connected: {calendar_data.get('calendar_connected', 'NOT SET')}")

            if not calendar_data.get("calendar_connected", False):
                print(f"❌ Calendar not connected flag is False")
                return None

            # Check if required tokens exist
            if not calendar_data.get("google_access_token"):
                print(f"❌ No access token found in database")
                return None

            print(f"✅ Token data found, decrypting...")

            tokens = {
                "access_token": self.decrypt_token(calendar_data["google_access_token"]),
                "token_type": "Bearer",
                "expiry": calendar_data.get("google_token_expiry")
            }

            if calendar_data.get("google_refresh_token"):
                tokens["refresh_token"] = self.decrypt_token(calendar_data["google_refresh_token"])
                print(f"✅ Refresh token also found and decrypted")
            else:
                print(f"⚠️ No refresh token found")

            print(f"✅ Successfully retrieved tokens for {identifier}")
            return tokens

        except Exception as e:
            print(f"❌ Error getting calendar tokens for {identifier}: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def disconnect_calendar(self, identifier: str) -> bool:
        """Disconnect Google Calendar"""
        if not self._initialized:
            self._initialize()

        try:
            # Handle both WhatsApp and Telegram identifiers
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')

            # First check if document exists
            doc_ref = self.db.collection('user_calendars').document(doc_id)
            doc = doc_ref.get()

            if not doc.exists:
                print(f"⚠️ Calendar document does not exist for {identifier}")
                return False

            # Update the document
            doc_ref.update({
                "calendar_connected": False,
                "updated_at": datetime.utcnow().isoformat()
            })
            print(f"✅ Calendar disconnected for {identifier}")
            return True
        except Exception as e:
            print(f"❌ Error disconnecting calendar for {identifier}: {e}")
            return False

    async def update_calendar_tokens(self, identifier: str, new_tokens: Dict[str, Any]) -> bool:
        """Update Google OAuth tokens"""
        if not self._initialized:
            self._initialize()

        try:
            encrypted_access_token = self.encrypt_token(new_tokens["access_token"])
            encrypted_refresh_token = self.encrypt_token(new_tokens["refresh_token"]) if new_tokens.get("refresh_token") else None

            update_data = {
                "google_access_token": encrypted_access_token,
                "google_token_expiry": new_tokens.get("expiry"),
                "updated_at": datetime.utcnow().isoformat()
            }

            if encrypted_refresh_token:
                update_data["google_refresh_token"] = encrypted_refresh_token

            # Handle both WhatsApp and Telegram identifiers
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('user_calendars').document(doc_id)
            doc_ref.update(update_data)
            return True
        except Exception as e:
            print(f"Error updating calendar tokens: {e}")
            return False

    # Usage Logging
    async def log_usage(self, identifier: str, event_count: int, success: bool, error_message: Optional[str] = None) -> bool:
        """Log usage for analytics and debugging for any identifier (WhatsApp or Telegram)"""
        if not self._initialized:
            self._initialize()

        try:
            log_data = {
                "identifier": identifier,
                "platform": "telegram" if identifier.startswith('tg_') or not identifier.startswith('+') else "whatsapp",
                "event_count": event_count,
                "success": success,
                "error_message": error_message,
                "timestamp": datetime.utcnow().isoformat()
            }

            # Use auto-generated ID for logs
            doc_ref = self.db.collection('usage_logs').document()
            doc_ref.set(log_data)
            print(f"✅ Usage logged for {identifier}: {event_count} events, success={success}")
            return True
        except Exception as e:
            print(f"❌ Error logging usage for {identifier}: {e}")
            return False

    async def get_usage_stats(self, identifier: str, days: int = 30) -> Dict[str, Any]:
        """Get usage statistics for the user by identifier"""
        if not self._initialized:
            self._initialize()

        try:
            # Get date range - safely calculate start date
            now = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            start_date = now

            # Calculate start date by subtracting days
            for _ in range(days):
                try:
                    if start_date.day > 1:
                        start_date = start_date.replace(day=start_date.day - 1)
                    else:
                        # Handle month boundary
                        if start_date.month > 1:
                            prev_month = start_date.month - 1
                            prev_year = start_date.year
                        else:
                            prev_month = 12
                            prev_year = start_date.year - 1

                        # Get last day of previous month
                        if prev_month in [1, 3, 5, 7, 8, 10, 12]:
                            last_day = 31
                        elif prev_month == 2:
                            # Check for leap year
                            if (prev_year % 4 == 0 and prev_year % 100 != 0) or (prev_year % 400 == 0):
                                last_day = 29
                            else:
                                last_day = 28
                        else:
                            last_day = 30

                        start_date = start_date.replace(year=prev_year, month=prev_month, day=last_day)
                except ValueError:
                    # If we hit an invalid date, break
                    break

            # Query usage logs
            docs = self.db.collection('usage_logs') \
                .where('identifier', '==', identifier) \
                .where('timestamp', '>=', start_date.isoformat()) \
                .stream()

            logs = [doc.to_dict() for doc in docs]
            successful_requests = len([log for log in logs if log["success"]])
            total_events = sum([log["event_count"] for log in logs if log["success"]])

            return {
                "total_requests": len(logs),
                "successful_requests": successful_requests,
                "total_events": total_events,
                "success_rate": (successful_requests / len(logs)) * 100 if logs else 0
            }
        except Exception as e:
            print(f"Error getting usage stats for {identifier}: {e}")
            return {
                "total_requests": 0,
                "successful_requests": 0,
                "total_events": 0,
                "success_rate": 0
            }

    # Usage Reset Methods
    async def reset_daily_usage_all_users(self) -> bool:
        """Reset daily usage for all users (call daily via cron)"""
        if not self._initialized:
            self._initialize()

        try:
            users_ref = self.db.collection('users')
            docs = users_ref.stream()

            batch = self.db.batch()
            for doc in docs:
                batch.update(doc.reference, {
                    "daily_usage": 0,
                    "updated_at": datetime.utcnow().isoformat()
                })

            batch.commit()
            return True
        except Exception as e:
            print(f"Error resetting daily usage: {e}")
            return False

    async def reset_monthly_usage_for_user(self, identifier: str) -> bool:
        """Reset monthly usage for specific user by identifier (call on billing cycle)"""
        if not self._initialized:
            self._initialize()

        try:
            # Create document ID (clean it for Firebase)
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('users').document(doc_id)
            doc_ref.update({
                "monthly_usage": 0,
                "updated_at": datetime.utcnow().isoformat()
            })
            print(f"✅ Reset monthly usage for {identifier}")
            return True
        except Exception as e:
            print(f"❌ Error resetting monthly usage for {identifier}: {e}")
            return False

    async def reset_all_usage_if_needed(self) -> Dict[str, int]:
        """Reset usage for users whose billing cycles have completed"""
        try:
            users_reset = 0
            users_ref = self.db.collection('users')
            docs = users_ref.stream()

            batch = self.db.batch()
            for doc in docs:
                user_data = doc.to_dict()
                identifier = user_data.get("identifier") or user_data.get("whatsapp_number") or user_data.get("telegram_id")

                if identifier and await self.should_reset_monthly_usage(identifier):
                    batch.update(doc.reference, {
                        "monthly_usage": 0,
                        "updated_at": datetime.utcnow().isoformat()
                    })
                    users_reset += 1

            if users_reset > 0:
                batch.commit()
                print(f"✅ Reset monthly usage for {users_reset} users")

            return {"users_reset": users_reset}
        except Exception as e:
            print(f"❌ Error in bulk usage reset: {e}")
            return {"users_reset": 0}

    async def should_reset_monthly_usage(self, identifier: str) -> bool:
        """Check if monthly usage should be reset based on user's billing cycle"""
        try:
            user = await self.get_user_by_identifier(identifier)
            if not user or not user.get("subscription_start_date"):
                return False

            start_date = datetime.fromisoformat(user["subscription_start_date"])
            now = datetime.utcnow()

            # Calculate months since subscription start
            months_since_start = (now.year - start_date.year) * 12 + (now.month - start_date.month)

            # Reset if it's been at least 1 month AND we're on/past the billing day
            if months_since_start >= 1:
                # Reset on the same day of the month as subscription start, or on the 1st if that day doesn't exist
                billing_day = start_date.day

                # Handle cases where billing day doesn't exist in current month (e.g., Feb 31 -> Feb 28/29)
                if now.month == 2 and billing_day > 28:
                    # February special case
                    if (now.year % 4 == 0 and now.year % 100 != 0) or (now.year % 400 == 0):
                        billing_day = 29  # Leap year
                    else:
                        billing_day = 28

                # Reset if we're on or past the billing day
                return now.day >= billing_day

            return False

        except Exception as e:
            print(f"❌ Error checking reset eligibility for {identifier}: {e}")
            return False

    # Subscription ID Lookup
    async def get_user_by_polar_subscription_id(self, polar_subscription_id: str) -> Optional[Dict[str, Any]]:
        """Get user by Polar subscription ID"""
        try:
            users_ref = self.db.collection('users')
            query = users_ref.where('polar_subscription_id', '==', polar_subscription_id).limit(1)
            docs = list(query.stream())

            if docs:
                return docs[0].to_dict()
            return None
        except Exception as e:
            print(f"Error finding user by subscription ID: {e}")
            return None

    async def update_user_preferences(self, identifier: str, preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        try:
            # Get current user data
            user = await self.get_user_by_identifier(identifier)
            if not user:
                print(f"❌ User not found for preferences update: {identifier}")
                return False

            # Merge preferences with existing ones
            current_prefs = user.get("preferences", {})
            current_prefs.update(preferences)

            # Create document ID (clean it for Firebase)
            doc_id = identifier.replace('+', '').replace('-', '').replace(' ', '').replace('tg_', '')
            doc_ref = self.db.collection('users').document(doc_id)

            # Update preferences
            doc_ref.update({
                "preferences": current_prefs,
                "updated_at": datetime.utcnow().isoformat()
            })

            print(f"✅ Updated preferences for {identifier}: {preferences}")
            return True

        except Exception as e:
            print(f"❌ Error updating preferences for {identifier}: {e}")
            return False

# Global database instance - lazily initialized
db = None

def get_db_instance():
    """Get the global database instance, creating it if necessary"""
    global db
    if db is None:
        db = DatabaseManager()
    return db
