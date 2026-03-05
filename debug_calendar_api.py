#!/usr/bin/env python3
"""
Debug Google Calendar API calls to identify token issues

This script tests the actual Google Calendar API calls to see why events can't be added.
"""

import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import components
from database import db
from google_calendar import calendar_manager

class CalendarAPIDebugger:
    """Debug Google Calendar API calls"""

    def __init__(self, user_identifier: str):
        self.user_id = user_identifier

    async def debug_calendar_api_calls(self):
        """Debug the Google Calendar API calls"""
        print("🔍 Debugging Google Calendar API calls for user:", self.user_id)
        print("=" * 70)

        # Step 1: Check tokens
        print("\n1️⃣ Checking stored tokens...")
        tokens = await db.get_calendar_tokens(self.user_id)

        if not tokens:
            print("❌ No tokens found")
            return

        print("✅ Tokens found:")
        print(f"   Access token exists: {'✅' if tokens.get('access_token') else '❌'}")
        print(f"   Refresh token exists: {'✅' if tokens.get('refresh_token') else '❌'}")
        print(f"   Token expiry: {tokens.get('expiry', 'Not set')}")

        # Check if token is expired
        if tokens.get('expiry'):
            expiry = datetime.fromisoformat(tokens['expiry'])
            now = datetime.now()
            print(f"   Token expires: {expiry}")
            print(f"   Current time: {now}")
            print(f"   Is expired: {'❌ YES' if expiry < now else '✅ NO'}")

        # Step 2: Test credential creation
        print("\n2️⃣ Testing credential creation...")
        try:
            credentials = await calendar_manager.get_valid_credentials(self.user_id)
            if credentials:
                print("✅ Credentials created successfully")
                print(f"   Access token: {credentials.token[:20]}...")
                print(f"   Refresh token: {'✅' if credentials.refresh_token else '❌'}")
                print(f"   Expiry: {credentials.expiry}")
                print(f"   Expired: {credentials.expired}")
            else:
                print("❌ Failed to create credentials")
                return
        except Exception as e:
            print(f"❌ Error creating credentials: {e}")
            return

        # Step 3: Test basic Calendar API call
        print("\n3️⃣ Testing basic Calendar API call...")
        try:
            from googleapiclient.discovery import build
            from googleapiclient.errors import HttpError

            service = build('calendar', 'v3', credentials=credentials)
            print("✅ Calendar service created")

            # Try to list calendars (simple API call)
            print("🔄 Testing calendar list API...")
            calendars_result = service.calendarList().list().execute()
            calendars = calendars_result.get('items', [])

            print(f"✅ Calendar list API works! Found {len(calendars)} calendars:")
            for cal in calendars[:3]:  # Show first 3
                print(f"   - {cal.get('summary')} ({cal.get('id')})")

        except HttpError as e:
            print(f"❌ Calendar API error: {e}")
            print(f"   Error details: {e.content}")
        except Exception as e:
            print(f"❌ Error testing Calendar API: {e}")
            import traceback
            traceback.print_exc()

        # Step 4: Test event creation
        print("\n4️⃣ Testing event creation...")
        try:
            # Create a simple test event
            test_event = {
                'summary': 'Test Event from Debug Script',
                'start': {
                    'dateTime': (datetime.now() + timedelta(hours=1)).isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': (datetime.now() + timedelta(hours=2)).isoformat(),
                    'timeZone': 'UTC',
                },
            }

            print("🔄 Creating test event...")
            created_event = service.events().insert(
                calendarId='primary',
                body=test_event
            ).execute()

            print("✅ Test event created successfully!")
            print(f"   Event ID: {created_event.get('id')}")
            print(f"   Event link: {created_event.get('htmlLink')}")

            # Clean up - delete the test event
            print("🧹 Cleaning up test event...")
            service.events().delete(
                calendarId='primary',
                eventId=created_event.get('id')
            ).execute()
            print("✅ Test event deleted")

        except HttpError as e:
            print(f"❌ Event creation failed: {e}")
            print(f"   Status code: {e.status_code}")
            print(f"   Error content: {e.content}")
        except Exception as e:
            print(f"❌ Error testing event creation: {e}")
            import traceback
            traceback.print_exc()

        # Step 5: Test token refresh
        print("\n5️⃣ Testing token refresh mechanism...")
        if credentials.expired:
            print("🔄 Token is expired, testing refresh...")
            try:
                from google.auth.transport.requests import Request
                credentials.refresh(Request())
                print("✅ Token refresh successful")
                print(f"   New access token: {credentials.token[:20]}...")
                print(f"   New expiry: {credentials.expiry}")

                # Update stored tokens
                await db.update_calendar_tokens(self.user_id, {
                    'access_token': credentials.token,
                    'refresh_token': credentials.refresh_token,
                    'expiry': credentials.expiry.isoformat() if credentials.expiry else None
                })
                print("✅ Tokens updated in database")

            except Exception as e:
                print(f"❌ Token refresh failed: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("✅ Token is not expired, refresh not needed")

    async def test_oauth_flow_freshness(self):
        """Test if we need a fresh OAuth flow"""
        print("\n🔄 Testing if fresh OAuth flow is needed...")
        print("=" * 50)

        # Try with a fresh OAuth flow simulation
        print("🎯 This would require manual OAuth flow testing")
        print("📋 To test fresh OAuth:")
        print("1. Send /disconnect in Telegram")
        print("2. Send /connect to get new OAuth link")
        print("3. Complete OAuth flow in browser")
        print("4. Test calendar functionality again")
        print("\n💡 This will help determine if the issue is with stored tokens or the OAuth flow itself")

def main():
    """Main debug function"""
    user_identifier = "tg_1080912561"

    print(f"🔍 Debugging Calendar API for user: {user_identifier}")
    print("This will test the actual Google Calendar API calls")

    debugger = CalendarAPIDebugger(user_identifier)

    # Run async debug
    asyncio.run(debugger.debug_calendar_api_calls())
    asyncio.run(debugger.test_oauth_flow_freshness())

if __name__ == "__main__":
    main()
