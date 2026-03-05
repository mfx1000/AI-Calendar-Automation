import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from database import db, get_db_instance

class GoogleCalendarManager:
    def __init__(self):
        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        self.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

        # Google Calendar integration is mandatory
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            raise ValueError(
                "Google Calendar integration is required. Please set:\n"
                "- GOOGLE_CLIENT_ID\n"
                "- GOOGLE_CLIENT_SECRET\n"
                "- GOOGLE_REDIRECT_URI\n\n"
                "For development, use ngrok: https://ngrok.com/\n"
                "Example: GOOGLE_REDIRECT_URI=https://abcd1234.ngrok.io/auth/google/callback"
            )

        self.enabled = True
        print("✅ Google Calendar integration enabled")

        self.scopes = [
            'https://www.googleapis.com/auth/calendar.events',
            'https://www.googleapis.com/auth/calendar.settings.readonly',  # For reading timezone
            'https://www.googleapis.com/auth/userinfo.email',
            'openid'  # Google automatically adds this scope
        ]

    def create_oauth_flow(self, identifier: str) -> str:
        """Create OAuth flow and return authorization URL"""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "redirect_uris": [self.redirect_uri],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token"
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )

        # Store state for later verification
        flow.state = identifier

        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='select_account consent',
            state=identifier  # Explicitly set state parameter
        )

        print(f"🔗 OAuth URL generated with state: {state}")
        print(f"🔗 Expected state: {identifier}")

        return authorization_url

    async def handle_oauth_callback(self, code: str, identifier: str, state: str = None) -> bool:
        """Handle OAuth callback and store tokens"""
        try:
            print(f"🔑 Processing OAuth callback for {identifier}")

            # Verify state parameter if provided
            if state and state != identifier:
                print(f"❌ State mismatch: expected {identifier}, got {state}")
                return False

            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "redirect_uris": [self.redirect_uri],
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token"
                    }
                },
                scopes=self.scopes,
                redirect_uri=self.redirect_uri
            )

            # Exchange code for tokens
            print(f"🔄 Exchanging authorization code for tokens...")
            flow.fetch_token(code=code)

            # Get credentials
            credentials = flow.credentials
            print(f"✅ Credentials obtained successfully")

            # Validate credentials
            if not credentials.token:
                print(f"❌ No access token received")
                return False

            # Convert to dict format for storage
            tokens = {
                'access_token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'expiry': credentials.expiry.isoformat() if credentials.expiry else None,
                'token_type': 'Bearer'
            }

            print(f"💾 Storing tokens for {identifier}...")
            print(f"   Access token: {'✅' if tokens['access_token'] else '❌'}")
            print(f"   Refresh token: {'✅' if tokens.get('refresh_token') else '❌'}")

            # Get database instance and store
            db_instance = get_db_instance()
            success = await db_instance.connect_calendar(identifier, tokens)
            print(f"📦 Database storage result: {success}")

            if success:
                # Verify the tokens were stored correctly
                stored_tokens = await db_instance.get_calendar_tokens(identifier)
                if stored_tokens:
                    print(f"✅ Token verification successful")
                    return True
                else:
                    print(f"❌ Token verification failed - tokens not found after storage")
                    return False
            else:
                print(f"❌ Token storage failed")
                return False

        except Exception as e:
            print(f"❌ OAuth callback error for {identifier}: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    async def get_valid_credentials(self, identifier: str) -> Optional[Credentials]:
        """Get valid credentials, refreshing if necessary"""
        try:
            # Get database instance
            db_instance = get_db_instance()

            # Get stored tokens
            tokens = await db_instance.get_calendar_tokens(identifier)
            if not tokens:
                return None

            # Create credentials object
            credentials = Credentials(
                token=tokens['access_token'],
                refresh_token=tokens.get('refresh_token'),
                token_uri='https://oauth2.googleapis.com/token',
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=self.scopes
            )

            # Check if token is expired and refresh if possible
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
                # Update stored tokens
                new_tokens = {
                    'access_token': credentials.token,
                    'refresh_token': credentials.refresh_token,
                    'expiry': credentials.expiry.isoformat() if credentials.expiry else None
                }
                await db_instance.update_calendar_tokens(identifier, new_tokens)

            return credentials

        except Exception as e:
            print(f"Error getting credentials for {identifier}: {str(e)}")
            return None

    async def add_events_to_calendar(self, identifier: str, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Add extracted events to user's Google Calendar with proper timezone handling

        Args:
            identifier: User identifier
            events: List of events from Gemini processing

        Returns:
            Dict with success status and details
        """
        try:
            credentials = await self.get_valid_credentials(identifier)
            if not credentials:
                return {
                    "success": False,
                    "error": "No valid calendar credentials found",
                    "events_added": 0
                }

            # Get user's timezone for accurate time storage
            user_timezone = await self.get_user_timezone(identifier)
            print(f"🌍 Adding events using timezone: {user_timezone}")

            # Build Calendar service
            service = build('calendar', 'v3', credentials=credentials)

            added_events = []
            failed_events = []

            for event in events:
                try:
                    # Convert event to Google Calendar format with user's timezone
                    calendar_event = self._format_event_for_calendar(event, user_timezone)

                    # Add to calendar
                    created_event = service.events().insert(
                        calendarId='primary',
                        body=calendar_event
                    ).execute()

                    added_events.append({
                        "title": event["title"],
                        "event_id": created_event.get("id"),
                        "html_link": created_event.get("htmlLink")
                    })

                except Exception as e:
                    failed_events.append({
                        "title": event["title"],
                        "error": str(e)
                    })
                    print(f"Failed to add event {event['title']}: {str(e)}")

            return {
                "success": len(added_events) > 0,
                "events_added": len(added_events),
                "added_events": added_events,
                "failed_events": failed_events,
                "total_attempted": len(events),
                "user_timezone": user_timezone
            }

        except HttpError as e:
            error_details = json.loads(e.content)
            return {
                "success": False,
                "error": f"Google Calendar API error: {error_details.get('error', {}).get('message', str(e))}",
                "events_added": 0
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}",
                "events_added": 0
            }

    async def get_user_timezone(self, identifier: str) -> str:
        """Get user's timezone using efficient cascading detection with minimal API calls"""
        try:
            credentials = await self.get_valid_credentials(identifier)
            if not credentials:
                print("🌍 No credentials found, using PST fallback")
                return 'America/Los_Angeles'

            service = build('calendar', 'v3', credentials=credentials)

            # PRIMARY METHOD: Calendar Settings API (requires scope, but most accurate)
            try:
                print("🌍 Checking calendar settings...")
                settings = service.settings().get(setting='timezone').execute()
                user_timezone = settings.get('value')
                if user_timezone and user_timezone != 'UTC':
                    print(f"✅ Primary detection successful: {user_timezone}")
                    return user_timezone
                else:
                    print(f"⚠️  Primary method returned UTC or empty, trying other methods")
            except Exception as e:
                print(f"⚠️  Primary method failed (scope not granted or API error): {type(e).__name__}")
                # Let's try to check if the scope was granted by attempting to get user info
                try:
                    user_info_service = build('oauth2', 'v2', credentials=credentials)
                    user_info = user_info_service.userinfo().get().execute()
                    print(f"✅ OAuth scopes appear to be working (email: {user_info.get('email', 'unknown')})")
                except Exception as scope_error:
                    print(f"❌ OAuth scope issue detected: {type(scope_error).__name__}")
                    print("💡 User needs to re-authorize with proper scopes")

            # SECONDARY METHOD: Calendar List (More reliable than email domain)
            try:
                print("🌍 Checking calendar list...")
                calendar_list = service.calendarList().list().execute()
                primary_calendar = None
                for cal in calendar_list.get('items', []):
                    if cal.get('primary', False):
                        primary_calendar = cal
                        break

                if primary_calendar and primary_calendar.get('timeZone'):
                    user_timezone = primary_calendar['timeZone']
                    print(f"✅ Calendar list detection: {user_timezone}")
                    return user_timezone
                else:
                    print("⚠️  Calendar list method returned UTC or no timezone")
            except Exception as e:
                print(f"⚠️  Calendar list method failed: {type(e).__name__}")

            # TERTIARY METHOD: Email Domain Detection (Last resort)
            try:
                print("🌍 Using email domain detection...")
                user_info_service = build('oauth2', 'v2', credentials=credentials)
                user_info = user_info_service.userinfo().get().execute()

                email = user_info.get('email', '')
                if email:
                    domain = email.split('@')[-1].lower()
                    print(f"📧 Email domain: {domain}")

                    # Efficient domain mapping - covers 80% of users
                    domain_timezones = {
                        'gmail.com': 'America/Los_Angeles',  # Most Gmail users are US-based
                        'yahoo.com': 'America/New_York',     # Yahoo default
                        'outlook.com': 'America/New_York',   # Outlook default
                        'hotmail.com': 'America/New_York',   # Hotmail default
                        'aol.com': 'America/New_York',       # AOL default
                        'protonmail.com': 'Europe/London',   # ProtonMail default
                    }

                    # Country-specific domains (highly accurate)
                    if '.co.uk' in domain:
                        return 'Europe/London'
                    elif '.ca' in domain:
                        return 'America/Toronto'
                    elif '.au' in domain:
                        return 'Australia/Sydney'
                    elif '.in' in domain:
                        return 'Asia/Kolkata'
                    elif '.jp' in domain:
                        return 'Asia/Tokyo'
                    elif domain in domain_timezones:
                        user_timezone = domain_timezones[domain]
                        print(f"✅ Email domain detection: {user_timezone}")
                        return user_timezone
                    else:
                        print(f"⚠️  Unknown domain {domain}, using fallback")

            except Exception as e:
                print(f"⚠️  Email domain detection failed: {type(e).__name__}")

            # FINAL FALLBACK: PST (covers most US users)
            print("🌍 Using PST fallback for US users")
            return 'America/Los_Angeles'

        except Exception as e:
            print(f"❌ Critical error in timezone detection: {type(e).__name__}")
            return 'America/Los_Angeles'

    def _format_event_for_calendar(self, event: Dict[str, Any], user_timezone: str = 'UTC') -> Dict[str, Any]:
        """Format event data for Google Calendar API with proper timezone support"""
        # Parse date and time
        event_date = datetime.strptime(event["date"], "%Y-%m-%d")
        start_time = datetime.strptime(event["start_time"], "%H:%M")

        # Combine date and time in naive datetime (no timezone info)
        start_datetime = event_date.replace(hour=start_time.hour, minute=start_time.minute)

        # Calculate end time (default 1 hour if not specified)
        if event.get("end_time"):
            end_time = datetime.strptime(event["end_time"], "%H:%M")
            end_datetime = event_date.replace(hour=end_time.hour, minute=end_time.minute)
        else:
            end_datetime = start_datetime + timedelta(hours=1)

        # Store event in user's timezone so it appears at the correct time
        # Google Calendar will handle the display correctly based on user's settings
        calendar_event = {
            'summary': event["title"],
            'start': {
                'dateTime': start_datetime.isoformat(),
                'timeZone': user_timezone,
            },
            'end': {
                'dateTime': end_datetime.isoformat(),
                'timeZone': user_timezone,
            }
        }

        # Add optional fields
        if event.get("location"):
            calendar_event["location"] = event["location"]

        if event.get("description"):
            calendar_event["description"] = event["description"]

        # Add metadata to help identify bot-created events
        calendar_event["source"] = {
            "title": "Calendar Bot",
            "url": "https://calendar-bot.example.com"  # Replace with your app URL
        }

        return calendar_event

    async def list_user_calendars(self, identifier: str) -> List[Dict[str, Any]]:
        """List user's available calendars"""
        try:
            credentials = await self.get_valid_credentials(identifier)
            if not credentials:
                return []

            service = build('calendar', 'v3', credentials=credentials)

            calendars_result = service.calendarList().list().execute()
            calendars = calendars_result.get('items', [])

            return [
                {
                    "id": cal.get("id"),
                    "name": cal.get("summary"),
                    "primary": cal.get("primary", False),
                    "access_role": cal.get("accessRole")
                }
                for cal in calendars
            ]

        except Exception as e:
            print(f"Error listing calendars for {identifier}: {str(e)}")
            return []

    async def disconnect_calendar(self, identifier: str) -> bool:
        """Disconnect calendar by removing stored tokens"""
        try:
            db_instance = get_db_instance()
            success = await db_instance.disconnect_calendar(identifier)
            return success
        except Exception as e:
            print(f"Error disconnecting calendar for {identifier}: {str(e)}")
            return False

# Global calendar manager instance
calendar_manager = GoogleCalendarManager()
