#!/usr/bin/env python3
"""
Comprehensive debugging script for Gemini processing issues
"""

import asyncio
import sys
import os
import json
from datetime import date, timedelta

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_json_parsing():
    """Test the exact JSON parsing logic from the error message"""

    print("🧪 Testing JSON Parsing Logic")
    print("=" * 50)

    # This is the exact JSON from the error message
    test_json = """[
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
    "title": "D1",
    "start_time": "09:50",
    "end_time": "10:40",
    "day_of_week": "Monday"
  }
]"""

    print("📋 Testing with sample JSON from error message:")
    print(test_json[:200] + "...")
    print()

    try:
        # Test the exact parsing logic from _parse_gemini_response
        response_text = test_json.strip()

        # Remove any markdown formatting if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()
        print(f"📝 After cleaning: {response_text[:100]}...")

        # Parse JSON
        events = json.loads(response_text)
        print(f"✅ JSON parsing successful! Found {len(events)} events")

        # Validate structure
        if not isinstance(events, list):
            print("❌ Events is not a list")
            return False

        print("📋 Sample events:")
        for i, event in enumerate(events[:3], 1):
            print(f"  {i}. {event}")

        # Test validation
        print("🔍 Testing event validation...")
        validated_events = []
        for event in events:
            required_fields = ["title", "start_time", "day_of_week"]

            # Check required fields
            missing_fields = []
            for field in required_fields:
                if field not in event or not event[field]:
                    missing_fields.append(field)

            if missing_fields:
                print(f"❌ Event missing fields: {missing_fields}")
                print(f"   Event: {event}")
                return False

            # Validate start_time format
            from datetime import datetime
            try:
                datetime.strptime(event["start_time"], "%H:%M")
            except ValueError:
                print(f"❌ Invalid start_time format: {event['start_time']}")
                return False

            if event.get("end_time"):
                try:
                    datetime.strptime(event["end_time"], "%H:%M")
                except ValueError:
                    print(f"❌ Invalid end_time format: {event['end_time']}")
                    return False

            validated_events.append(event)

        print(f"✅ All {len(validated_events)} events validated successfully!")
        return True

    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing failed: {str(e)}")
        print(f"   Text: {test_json[:200]}...")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_date_calculation():
    """Test the date calculation logic"""

    print("\n🧪 Testing Date Calculation Logic")
    print("=" * 50)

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
        }
    ]

    from datetime import date as date_class
    print(f"📅 Today: {date_class.today()}")
    print(f"📅 Today is: {date_class.today().strftime('%A')}")

    try:
        from datetime import datetime, timedelta

        today = date.today()
        current_weekday = today.weekday()

        day_mapping = {
            "Monday": 0, "Tuesday": 1, "Wednesday": 2,
            "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6
        }

        processed_events = []

        for event in test_events:
            event_weekday = day_mapping.get(event["day_of_week"], 0)

            if event_weekday >= current_weekday:
                days_ahead = event_weekday - current_weekday
                event_date = today + timedelta(days=days_ahead)
            else:
                days_ahead = (7 - current_weekday) + event_weekday
                event_date = today + timedelta(days=days_ahead)

            processed_events.append({
                "title": event["title"],
                "date": event_date.strftime("%Y-%m-%d"),
                "start_time": event["start_time"],
                "end_time": event.get("end_time"),
                "day_of_week": event["day_of_week"]
            })

        print(f"✅ Date calculation successful! Created {len(processed_events)} events")

        for event in processed_events:
            print(f"  📅 {event['title']} - {event['date']} ({event['day_of_week']})")

        return len(processed_events) > 0

    except Exception as e:
        print(f"❌ Date calculation failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_full_pipeline():
    """Test the complete processing pipeline"""

    print("\n🧪 Testing Full Processing Pipeline")
    print("=" * 50)

    # Test JSON parsing first
    if not test_json_parsing():
        print("❌ JSON parsing failed - pipeline test aborted")
        return False

    # Test date calculation
    if not test_date_calculation():
        print("❌ Date calculation failed - pipeline test aborted")
        return False

    print("✅ Full pipeline test completed successfully!")
    return True

async def test_gemini_api():
    """Test Gemini API directly"""

    print("\n🧪 Testing Gemini API Directly")
    print("=" * 50)

    try:
        import google.generativeai as genai
        from PIL import Image
        import io

        # Check API key
        api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
        if not api_key:
            print("❌ GOOGLE_GEMINI_API_KEY not found")
            return False

        print("🔑 API key found")

        # Configure Gemini
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        print("✅ Gemini model initialized")

        # Create a minimal test image (1x1 pixel)
        test_image = Image.new('RGB', (1, 1), color='red')
        img_buffer = io.BytesIO()
        test_image.save(img_buffer, format='PNG')
        image_data = img_buffer.getvalue()

        print(f"📸 Created test image, size: {len(image_data)} bytes")

        # Test API call
        prompt = "Return a JSON array with one test event: [{'title': 'Test Event', 'start_time': '09:00', 'end_time': '10:00', 'day_of_week': 'Monday'}]"

        print("🔄 Calling Gemini API...")
        response = model.generate_content(
            [prompt, test_image],
            generation_config=genai.types.GenerateConfig(
                temperature=0.1,
                max_output_tokens=2048,
                response_mime_type="application/json"
            )
        )

        print(f"✅ API call successful, response type: {type(response)}")

        if hasattr(response, 'text'):
            response_text = response.text
            print(f"📝 Response length: {len(response_text)}")
            print(f"📝 Response preview: {response_text[:200]}...")

            # Try to parse it
            try:
                parsed = json.loads(response_text.strip())
                print(f"✅ Response is valid JSON with {len(parsed) if isinstance(parsed, list) else 'unknown'} items")
                return True
            except json.JSONDecodeError as e:
                print(f"❌ Response is not valid JSON: {str(e)}")
                return False
        else:
            print(f"❌ No text attribute in response: {dir(response)}")
            return False

    except Exception as e:
        print(f"❌ Gemini API test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""

    print("🔍 COMPREHENSIVE GEMINI DEBUGGING")
    print("=" * 60)

    # Test 1: JSON parsing
    json_success = test_json_parsing()

    # Test 2: Date calculation
    date_success = test_date_calculation()

    # Test 3: Gemini API (async)
    print("\n🔄 Testing Gemini API...")
    gemini_success = asyncio.run(test_gemini_api())

    # Summary
    print("\n📊 TEST SUMMARY")
    print("=" * 60)
    print(f"JSON Parsing: {'✅ PASS' if json_success else '❌ FAIL'}")
    print(f"Date Calculation: {'✅ PASS' if date_success else '❌ FAIL'}")
    print(f"Gemini API: {'✅ PASS' if gemini_success else '❌ FAIL'}")

    all_pass = json_success and date_success and gemini_success
    print(f"\nOverall: {'✅ ALL TESTS PASSED' if all_pass else '❌ SOME TESTS FAILED'}")

    if not all_pass:
        print("\n🔧 DEBUGGING RECOMMENDATIONS:")
        if not json_success:
            print("- The JSON parsing issue is likely due to special characters or encoding")
            print("- Check if the response contains invisible characters")
        if not date_success:
            print("- Date calculation should work with the current logic")
            print("- Check if today/weekday calculation is correct")
        if not gemini_success:
            print("- Gemini API key might be invalid")
            print("- Network connectivity issues")
            print("- API quota exceeded")

    return all_pass

if __name__ == "__main__":
    main()
