#!/usr/bin/env python3
"""
Test script to debug the full processing pipeline in Gemini processor
"""

import asyncio
import os
import sys
from datetime import date

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_full_processing():
    """Test the full processing pipeline without API calls"""

    print("🧪 Testing Full Processing Pipeline")
    print("=" * 50)

    # Mock the Gemini response (from your actual terminal output)
    mock_gemini_response = """[
  {
    "title": "A1",
    "start_time": "08:00",
    "end_time": "08:50",
    "day_of_week": "Monday"
  },
  {
    "title": "F1",
    "start_time": "08:55",
    "end_time": "09:45",
    "day_of_week": "Monday"
  },
  {
    "title": "B1",
    "start_time": "08:00",
    "end_time": "08:50",
    "day_of_week": "Tuesday"
  }
]"""

    print("📋 Mock Gemini Response:")
    print(mock_gemini_response[:200] + "..." if len(mock_gemini_response) > 200 else mock_gemini_response)
    print()

    # Test the parsing logic
    print("🔄 Testing JSON parsing...")
    try:
        import json
        raw_events = json.loads(mock_gemini_response.strip())
        print(f"✅ JSON parsing successful! Found {len(raw_events)} raw events")
        print()

        print("📋 Raw events:")
        for i, event in enumerate(raw_events, 1):
            print(f"  {i}. {event['title']} - {event['day_of_week']} {event['start_time']}-{event.get('end_time', 'N/A')}")
        print()

    except Exception as e:
        print(f"❌ JSON parsing failed: {str(e)}")
        return

    # Test date calculation
    print("🔄 Testing date calculation...")
    try:
        from datetime import datetime, timedelta

        today = date.today()
        current_weekday = today.weekday()  # Monday = 0

        day_mapping = {
            "Monday": 0, "Tuesday": 1, "Wednesday": 2,
            "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6
        }

        processed_events = []

        for event in raw_events:
            event_weekday = day_mapping.get(event["day_of_week"], 0)

            # Current day forward + carryover logic
            if event_weekday >= current_weekday:
                # This week
                days_ahead = event_weekday - current_weekday
                event_date = today + timedelta(days=days_ahead)
            else:
                # Next week (carryover)
                days_ahead = (7 - current_weekday) + event_weekday
                event_date = today + timedelta(days=days_ahead)

            # Create event for Google Calendar
            processed_events.append({
                "title": event["title"],
                "date": event_date.strftime("%Y-%m-%d"),
                "start_time": event["start_time"],
                "end_time": event.get("end_time"),
                "day_of_week": event["day_of_week"]
            })

        print(f"✅ Date calculation successful! Found {len(processed_events)} processed events")
        print()

        print("📅 Processed events with dates:")
        for i, event in enumerate(processed_events, 1):
            print(f"  {i}. {event['title']} - {event['date']} ({event['day_of_week']}) {event['start_time']}-{event.get('end_time', 'N/A')}")
        print()

    except Exception as e:
        print(f"❌ Date calculation failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return

    # Test the final result structure
    print("🔄 Testing final result structure...")
    final_result = {
        "success": True,
        "events": processed_events,
        "event_count": len(processed_events),
        "whatsapp_number": "tg_1080912561"
    }

    print("📋 Final result structure:")
    print(f"  success: {final_result['success']}")
    print(f"  events: {len(final_result['events'])} events")
    print(f"  event_count: {final_result['event_count']}")
    print(f"  whatsapp_number: {final_result['whatsapp_number']}")
    print()

    # Test the bot logic
    print("🔄 Testing bot logic...")
    success = final_result["success"]
    events = final_result["events"]

    if not success or not events:
        print("❌ Bot would show: No events found in this image")
        print("   success:", success)
        print("   events:", len(events) if events else 0)
    else:
        print("✅ Bot would show: Found events!")
        print(f"   Would display {len(events)} events for confirmation")

    print()
    print("🔍 Debug info:")
    print(f"  Current date: {date.today()}")
    print(f"  Current weekday: {date.today().weekday()}")

if __name__ == "__main__":
    asyncio.run(test_full_processing())
