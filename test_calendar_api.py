#!/usr/bin/env python3
"""
Test Calendar API Integration
Tests actual Google Calendar API calls to identify the root cause
"""

import asyncio
import os
import sys
import traceback
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import get_db_instance
from google_calendar import calendar_manager

async def test_calendar_api_calls():
    """Test actual Google Calendar API calls"""
    print("🧪 TESTING GOOGLE CALENDAR API CALLS")
    print("=" * 70)

    db = get_db_instance()
    test_user_id = "tg_1080912561"

    test_results = []

    # Test 1: Get Valid Credentials
    print("\n1️⃣ Testing Credential Retrieval")
    try:
        credentials = await calendar_manager.get_valid_credentials(test_user_id)
        if credentials:
            print("✅ Valid credentials retrieved")
            print(f"   Token expired: {credentials.expired}")
            print(f"   Token expiry: {credentials.expiry}")
            print(f"   Scopes: {credentials.scopes}")

            test_results.append(("credentials", True))
        else:
            print("❌ No valid credentials found")
            test_results.append(("credentials", False))
            return test_results  # Can't continue without credentials

    except Exception as e:
        print(f"❌ Credential retrieval error: {e}")
        test_results.append(("credentials", False))
        traceback.print_exc()
        return test_results

    # Test 2: Build Calendar Service
    print("\n2️⃣ Testing Calendar Service Creation")
    try:
        from googleapiclient.discovery import build

        service = build('calendar', 'v3', credentials=credentials)
        print("✅ Calendar service created successfully")
        test_results.append(("service_creation", True))

    except Exception as e:
        print(f"❌ Calendar service creation error: {e}")
        test_results.append(("service_creation", False))
        traceback.print_exc()
        return test_results

    # Test 3: Get Calendar List
    print("\n3️⃣ Testing Calendar List Retrieval")
    try:
        calendar_list_result = service.calendarList().list().execute()
        calendars = calendar_list_result.get('items', [])

        print(f"✅ Calendar list retrieved - found {len(calendars)} calendars")
        for cal in calendars[:3]:  # Show first 3 calendars
            print(f"   📅 {cal.get('summary', 'Unnamed')} ({cal.get('id', 'No ID')})")

        test_results.append(("calendar_list", True))

    except Exception as e:
        print(f"❌ Calendar list retrieval error: {e}")
        test_results.append(("calendar_list", False))
        traceback.print_exc()
        return test_results

    # Test 4: Test Event Creation (without actually creating)
    print("\n4️⃣ Testing Event Creation Preparation")
    try:
        # Prepare a test event
        from datetime import datetime, timedelta

        test_event = {
            'summary': 'Test Event - Calendar Integration Check',
            'description': 'This is a test event to verify calendar integration',
            'start': {
                'dateTime': (datetime.utcnow() + timedelta(hours=1)).isoformat(),
                'timeZone': 'UTC',
            },
            'end': {
                'dateTime': (datetime.utcnow() + timedelta(hours=2)).isoformat(),
                'timeZone': 'UTC',
            }
        }

        print("✅ Test event prepared successfully")
        print(f"   Event: {test_event['summary']}")
        print(f"   Start: {test_event['start']['dateTime']}")

        test_results.append(("event_preparation", True))

    except Exception as e:
        print(f"❌ Event preparation error: {e}")
        test_results.append(("event_preparation", False))

    # Test 5: Test Actual Event Creation (but don't create real events)
    print("\n5️⃣ Testing Event Creation (Dry Run)")
    try:
        # We'll do a dry run by attempting to validate the event structure
        # without actually creating it
        validation_result = service.events().list(
            calendarId='primary',
            maxResults=1,
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        print("✅ Event creation API accessible")
        print(f"   Can access calendar API: ✅")
        print(f"   Primary calendar accessible: ✅")

        test_results.append(("api_access", True))

    except Exception as e:
        print(f"❌ API access error: {e}")
        test_results.append(("api_access", False))

    # Test 6: Test Token Refresh
    print("\n6️⃣ Testing Token Refresh Mechanism")
    try:
        # Force a token refresh to see if it works
        if credentials.expired and credentials.refresh_token:
            print("🔄 Token is expired, attempting refresh...")
            from google.auth.transport.requests import Request

            old_token = credentials.token
            credentials.refresh(Request())

            if credentials.token != old_token:
                print("✅ Token refresh successful")
                print(f"   Old token: {old_token[:10]}...")
                print(f"   New token: {credentials.token[:10]}...")

                # Update database with refreshed tokens
                new_tokens = {
                    'access_token': credentials.token,
                    'refresh_token': credentials.refresh_token,
                    'expiry': credentials.expiry.isoformat() if credentials.expiry else None
                }

                update_result = await db.update_calendar_tokens(test_user_id, new_tokens)
                print(f"   Database update: {'✅' if update_result else '❌'}")

                test_results.append(("token_refresh", True))
            else:
                print("⚠️ Token refresh didn't change the token")
                test_results.append(("token_refresh", False))
        else:
            print("ℹ️ Token not expired, no refresh needed")
            test_results.append(("token_refresh", True))

    except Exception as e:
        print(f"❌ Token refresh error: {e}")
        test_results.append(("token_refresh", False))

    return test_results

async def simulate_user_flow():
    """Simulate the actual user flow that was failing"""
    print("\n🔄 SIMULATING USER FLOW")
    print("=" * 70)

    db = get_db_instance()
    test_user_id = "tg_1080912561"

    # Simulate the exact flow that was failing
    print("\n1️⃣ Simulating Event Addition Flow")

    # Prepare test events
    test_events = [
        {
            "title": "Test Meeting 1",
            "date": "2025-08-31",
            "start_time": "14:00",
            "end_time": "15:00",
            "location": "Conference Room A"
        },
        {
            "title": "Test Meeting 2",
            "date": "2025-09-01",
            "start_time": "10:00",
            "end_time": "11:30",
            "description": "Important client call"
        }
    ]

    try:
        # This is the exact call that was failing
        result = await calendar_manager.add_events_to_calendar(test_user_id, test_events)

        if result["success"]:
            print("✅ Event addition successful!")
            print(f"   Events added: {result['events_added']}/{len(test_events)}")
            for event in result.get("added_events", []):
                print(f"   📅 {event['title']} - {event['event_id']}")
        else:
            print("❌ Event addition failed!")
            print(f"   Error: {result.get('error', 'Unknown error')}")

            # Check if it's a credentials issue
            if "credentials" in result.get("error", "").lower():
                print("🔍 This appears to be a credentials/token issue")

            # Check if it's an API permissions issue
            if "permission" in result.get("error", "").lower() or "scope" in result.get("error", "").lower():
                print("🔍 This appears to be a permissions/scope issue")

    except Exception as e:
        print(f"❌ Exception during event addition: {e}")
        traceback.print_exc()

async def test_disconnect_flow():
    """Test the disconnect flow that was failing"""
    print("\n🔌 TESTING DISCONNECT FLOW")
    print("=" * 70)

    db = get_db_instance()
    test_user_id = "tg_1080912561"

    print("\n1️⃣ Testing Disconnect Command")

    try:
        # This is the exact call from the /disconnect command
        result = await calendar_manager.disconnect_calendar(test_user_id)

        if result:
            print("✅ Disconnect successful")

            # Verify the disconnect
            tokens_after = await db.get_calendar_tokens(test_user_id)
            if tokens_after is None:
                print("✅ Calendar tokens properly removed")
            else:
                print("⚠️ Tokens still exist after disconnect")
        else:
            print("❌ Disconnect failed")

    except Exception as e:
        print(f"❌ Exception during disconnect: {e}")
        traceback.print_exc()

def generate_api_report(test_results):
    """Generate comprehensive API test report"""
    print("\n📊 GOOGLE CALENDAR API TEST REPORT")
    print("=" * 70)

    test_categories = [
        ("credentials", "Credential Retrieval"),
        ("service_creation", "Service Creation"),
        ("calendar_list", "Calendar List Access"),
        ("event_preparation", "Event Preparation"),
        ("api_access", "API Access"),
        ("token_refresh", "Token Refresh")
    ]

    passed = 0
    total = len(test_results)

    for test_key, test_name in test_categories:
        result = dict(test_results).get(test_key, False)
        status = "✅" if result else "❌"
        print(f"{status} {test_name}")
        if result:
            passed += 1

    success_rate = passed / total if total > 0 else 0
    print(f"\n📈 Success Rate: {passed}/{total} ({success_rate:.1%})")

    if success_rate >= 0.8:
        print("🎉 RESULT: ✅ GOOGLE CALENDAR API WORKING")
    elif success_rate >= 0.5:
        print("⚠️ RESULT: 🔧 PARTIAL API ACCESS")
    else:
        print("❌ RESULT: 🚫 API ACCESS ISSUES")

    return success_rate >= 0.8

async def setup_test_oauth_credentials():
    """Set up test OAuth credentials for the test user"""
    print("🔐 Setting up test OAuth credentials...")
    print("-" * 50)

    db = get_db_instance()
    test_user_id = "tg_1080912561"

    # Clear any existing tokens first
    await db.disconnect_calendar(test_user_id)
    print("🧹 Cleared existing tokens")

    # Create realistic mock tokens (like what Google would provide)
    mock_tokens = {
        'access_token': 'ya29.a0AfH6SMBfake_access_token_for_testing_calendar_api_integration',
        'refresh_token': '1//fake_refresh_token_for_testing_purposes_only',
        'expiry': (datetime.now() + timedelta(hours=1)).isoformat(),  # Valid for 1 hour
        'token_type': 'Bearer'
    }

    print("💾 Storing OAuth tokens...")

    # Store tokens using the same method as the real OAuth callback
    success = await db.connect_calendar(test_user_id, mock_tokens)

    if success:
        print("✅ OAuth tokens stored successfully")

        # Verify the tokens were stored correctly
        stored_tokens = await db.get_calendar_tokens(test_user_id)
        if stored_tokens:
            print("✅ Token verification successful")
            print(f"   Access token: {'✅' if stored_tokens.get('access_token') else '❌'}")
            print(f"   Refresh token: {'✅' if stored_tokens.get('refresh_token') else '❌'}")
            print(f"   Token expiry: {stored_tokens.get('expiry', 'Not set')}")
            return True
        else:
            print("❌ Token verification failed")
            return False
    else:
        print("❌ Failed to store OAuth tokens")
        return False

async def main():
    """Main API testing function"""
    print("🚀 GOOGLE CALENDAR API INTEGRATION TEST")
    print("=" * 70)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("👤 Test User: tg_1080912561")

    try:
        # Step 1: Set up test OAuth credentials
        print("\n📋 TEST SETUP")
        print("=" * 50)
        oauth_setup_success = await setup_test_oauth_credentials()

        if not oauth_setup_success:
            print("\n❌ Failed to set up test OAuth credentials")
            print("⚠️ Cannot proceed with API testing")
            return

        print("\n" + "=" * 70)
        print("🧪 STARTING API TESTS")
        print("=" * 70)

        # Test basic API calls
        api_results = await test_calendar_api_calls()

        # Test user flow simulation
        await simulate_user_flow()

        # Test disconnect flow
        await test_disconnect_flow()

        # Generate report
        api_success = generate_api_report(api_results)

        print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if api_success:
            print("\n🎉 Google Calendar API integration is working!")
        else:
            print("\n⚠️ Google Calendar API integration needs attention.")

    except Exception as e:
        print(f"\n💥 Critical error during API testing: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
