#!/usr/bin/env python3
"""
Test script to debug date calculation issues in Gemini processor
"""

import sys
import os
from datetime import date, timedelta
from typing import List, Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Create a minimal instance just for date calculation
class DateCalculator:
    def calculate_event_dates(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate actual dates using current day forward + carryover logic"""
        from datetime import datetime, timedelta, date

        today = date.today()
        current_weekday = today.weekday()  # Monday = 0

        day_mapping = {
            "Monday": 0, "Tuesday": 1, "Wednesday": 2,
            "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6
        }

        processed_events = []

        for event in events:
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
                "end_time": event.get("end_time"),  # May be None
                "day_of_week": event["day_of_week"]
            })

        return processed_events

date_calculator = DateCalculator()

def test_date_calculation():
    """Test the date calculation logic with sample events"""

    print("🧪 Testing Date Calculation Logic")
    print("=" * 50)

    # Test events from your actual data
    test_events = [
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
    ]

    print(f"📅 Today: {date.today()}")
    print(f"📅 Today is: {date.today().strftime('%A')}")
    print(f"📅 Weekday number: {date.today().weekday()}")
    print()

    print("📋 Raw events from Gemini:")
    for i, event in enumerate(test_events, 1):
        print(f"  {i}. {event['title']} - {event['day_of_week']} {event['start_time']}-{event['end_time']}")
    print()

    # Test the calculation
    print("🔄 Calculating dates...")
    try:
        result = date_calculator.calculate_event_dates(test_events)
        print(f"✅ Date calculation successful! Found {len(result)} events")
        print()

        print("📅 Processed events with dates:")
        for i, event in enumerate(result, 1):
            event_date = event['date']
            print(f"  {i}. {event['title']} - {event_date} ({event['day_of_week']}) {event['start_time']}-{event.get('end_time', 'N/A')}")

    except Exception as e:
        print(f"❌ Date calculation failed: {str(e)}")
        import traceback
        traceback.print_exc()

    print()
    print("🔍 Debug info:")
    print(f"  Current date: {date.today()}")
    print(f"  Current weekday: {date.today().weekday()}")  # 0=Monday, 6=Sunday

if __name__ == "__main__":
    test_date_calculation()
