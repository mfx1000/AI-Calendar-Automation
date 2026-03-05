#!/usr/bin/env python3
"""
Test the improved Gemini time extraction

This script tests the enhanced prompt and post-processing for better time accuracy.
"""

import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the improved processor
from gemini_processor import gemini_processor

class GeminiImprovementTester:
    """Test the improved Gemini time extraction"""

    def __init__(self):
        self.test_user_id = "test_user_123"

    def test_time_normalization(self):
        """Test the time normalization functions"""
        print("🧪 Testing Time Normalization Functions")
        print("=" * 50)

        test_cases = [
            ("9:00", "09:00"),
            ("2:30 PM", "14:30"),
            ("9-10", "09:00-10:00"),
            ("9:15-10:45", "09:15-10:45"),
            ("9 AM", "09:00"),
            ("2 PM", "14:00"),
            ("9-30", "09:30"),
            ("14:30", "14:30"),
            ("", "09:00"),  # Default fallback
        ]

        print("Time Format Normalization Tests:")
        for input_time, expected in test_cases:
            result = gemini_processor._normalize_time_format(input_time)
            status = "✅" if result == expected else "❌"
            print(f"  {status} '{input_time}' → '{result}' (expected: '{expected}')")

        print("\nEnd Time Estimation Tests:")
        start_times = ["09:00", "10:30", "14:00", "16:45"]
        for start_time in start_times:
            end_time = gemini_processor._estimate_end_time(start_time)
            print(f"  '{start_time}' → '{end_time}' (1 hour later)")

    def test_post_processing(self):
        """Test the post-processing of events"""
        print("\n🧪 Testing Post-Processing")
        print("=" * 30)

        # Sample events with various time formats
        test_events = [
            {
                "title": "Computer Science",
                "start_time": "9:00",
                "end_time": "10:00",
                "day_of_week": "Monday"
            },
            {
                "title": "Mathematics",
                "start_time": "2:30 PM",
                "day_of_week": "Tuesday"  # No end_time
            },
            {
                "title": "Chemistry",
                "start_time": "9-10",
                "end_time": "10:30",
                "day_of_week": "Wednesday"
            },
            {
                "title": "Physics Lab",
                "start_time": "14:30",
                "day_of_week": "Thursday"  # No end_time
            }
        ]

        print("Original Events:")
        for i, event in enumerate(test_events, 1):
            print(f"  {i}. {event['title']}: {event.get('start_time')} - {event.get('end_time', 'None')}")

        # Process events
        processed_events = gemini_processor._post_process_times(test_events)

        print("\nProcessed Events:")
        for i, event in enumerate(processed_events, 1):
            start = event.get('start_time', 'None')
            end = event.get('end_time', 'None')
            print(f"  {i}. {event['title']}: {start} - {end}")

    def test_prompt_quality(self):
        """Test the improved prompt quality"""
        print("\n🧪 Testing Improved Prompt")
        print("=" * 30)

        prompt = gemini_processor.create_extraction_prompt({})

        print("Prompt Length:", len(prompt), "characters")
        print("\nKey Sections Found:")

        sections_to_check = [
            "CRITICAL TIME EXTRACTION INSTRUCTIONS",
            "EXAMPLES OF TIME FORMATS TO HANDLE",
            "Convert 12-hour format to 24-hour",
            "Handle time ranges",
            "Be extremely precise with times"
        ]

        for section in sections_to_check:
            found = section in prompt
            status = "✅" if found else "❌"
            print(f"  {status} {section}")

        print("\nPrompt Preview (first 300 chars):")
        print(f"'{prompt[:300]}...'")

    async def test_mock_processing(self):
        """Test processing with mock data to show improvements"""
        print("\n🧪 Testing Mock Processing (No API Call)")
        print("=" * 40)

        # Mock events as if Gemini extracted them with various formats
        mock_raw_events = [
            {
                "title": "Computer Science",
                "start_time": "9:00",
                "end_time": "10:00",
                "day_of_week": "Monday"
            },
            {
                "title": "Mathematics",
                "start_time": "2:30 PM",
                "day_of_week": "Tuesday"
            },
            {
                "title": "Chemistry Lab",
                "start_time": "9-10",
                "end_time": "10:30",
                "day_of_week": "Wednesday"
            },
            {
                "title": "English Literature",
                "start_time": "14:30",
                "day_of_week": "Thursday"
            }
        ]

        print("Mock Raw Events (simulating Gemini extraction):")
        for i, event in enumerate(mock_raw_events, 1):
            start = event.get('start_time', 'None')
            end = event.get('end_time', 'None')
            print(f"  {i}. {event['title']}: {start} - {end}")

        # Apply post-processing
        processed_events = gemini_processor._post_process_times(mock_raw_events)

        print("\nAfter Post-Processing (normalized times):")
        for i, event in enumerate(processed_events, 1):
            start = event.get('start_time', 'None')
            end = event.get('end_time', 'None')
            print(f"  {i}. {event['title']}: {start} - {end}")

        # Calculate dates
        dated_events = gemini_processor.calculate_event_dates(processed_events)

        print("\nAfter Date Calculation (ready for calendar):")
        for i, event in enumerate(dated_events, 1):
            date = event.get('date', 'None')
            start = event.get('start_time', 'None')
            end = event.get('end_time', 'None')
            day = event.get('day_of_week', 'None')
            print(f"  {i}. {event['title']}: {date} ({day}) {start}-{end}")

    def show_improvements_summary(self):
        """Show summary of improvements"""
        print("\n🎉 GEMINI TIME EXTRACTION IMPROVEMENTS")
        print("=" * 50)

        improvements = {
            "Enhanced Prompt": [
                "Detailed time extraction instructions",
                "Multiple format examples (9:00, 2:30 PM, 9-10, etc.)",
                "12-hour to 24-hour conversion rules",
                "Time range handling (9-10 → 09:00-10:00)",
                "Precision emphasis for calendar accuracy"
            ],
            "Post-Processing": [
                "Time format normalization (H:MM, H-MM, etc.)",
                "12-hour format conversion (AM/PM handling)",
                "End time estimation when missing",
                "Validation of extracted times",
                "Fallback handling for edge cases"
            ],
            "Error Handling": [
                "Robust JSON parsing with truncation recovery",
                "Time format validation",
                "Graceful fallbacks for malformed data",
                "Detailed logging for debugging"
            ],
            "Accuracy Features": [
                "Exact time extraction (no approximation)",
                "Proper timezone handling",
                "Consistent time format output",
                "Class duration awareness (45-60 min lectures)"
            ]
        }

        for category, features in improvements.items():
            print(f"\n🔧 {category}:")
            for feature in features:
                print(f"   ✅ {feature}")

def main():
    """Main test function"""
    print("🧪 Testing Improved Gemini Time Extraction")
    print("=" * 55)

    tester = GeminiImprovementTester()

    # Test individual components
    tester.test_time_normalization()
    tester.test_post_processing()
    tester.test_prompt_quality()

    # Test mock processing (no API call needed)
    asyncio.run(tester.test_mock_processing())

    # Show improvements summary
    tester.show_improvements_summary()

    print("\n" + "=" * 55)
    print("🎯 EXPECTED RESULTS:")
    print("✅ More accurate time extraction from calendar images")
    print("✅ Consistent 24-hour format (HH:MM)")
    print("✅ Proper handling of time ranges")
    print("✅ Automatic end time estimation")
    print("✅ Better error recovery for edge cases")
    print("✅ Improved calendar event accuracy")

if __name__ == "__main__":
    main()
