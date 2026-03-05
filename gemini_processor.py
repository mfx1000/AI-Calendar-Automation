import google.generativeai as genai
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, date, timedelta
import locale
import base64
import io
from PIL import Image
import os

class GeminiProcessor:
    def __init__(self):
        self.api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_GEMINI_API_KEY environment variable is required")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')

    def encode_image_to_base64(self, image_data: bytes) -> str:
        """Convert image bytes to base64 string"""
        return base64.b64encode(image_data).decode('utf-8')



    def create_extraction_prompt(self, date_context: Dict[str, Any]) -> str:
        """Create an improved, detailed prompt for precise calendar event extraction"""
        return """Extract all events from this calendar image with maximum precision and accuracy.

CRITICAL TIME EXTRACTION INSTRUCTIONS:
- Extract times EXACTLY as shown - do not estimate or approximate
- Look for time patterns like: 9:00, 9:30, 10:15, 2:30 PM, 14:30, 9-10, 9:00-10:30
- Convert 12-hour format to 24-hour: 9:00 AM → 09:00, 2:30 PM → 14:30
- Handle time ranges: 9-10 becomes 09:00-10:00, 9:00-10:30 stays 09:00-10:30
- If only start time shown, use the class length or default 1 hour: 09:00-10:00
- For classes/subjects, typical lengths: 45-60 minutes for lectures, 90 minutes for labs

DAY OF WEEK RULES:
- Extract day exactly as shown: Monday, Tuesday, etc.
- Convert abbreviations: M=Monday, T=Tuesday, W=Wednesday, R=Thursday, F=Friday, S=Saturday, U=Sunday
- If no day shown, use the calendar's day context

EVENT TITLE EXTRACTION:
- Use the exact title as shown or Use the exact subject/class name as shown
- Include course codes if present (e.g., "CS 101", "MATH 201")
- Do not abbreviate or modify names

VALIDATION RULES:
- Only extract actual academic/timetable/work events
- Skip holidays, notes, or non-schedule items
- Each event must have: title, start_time, day_of_week
- end_time is optional but preferred

Return ONLY a JSON array in this exact format:
[
  {
    "title": "Computer Science",
    "start_time": "09:00",
    "end_time": "10:00",
    "day_of_week": "Monday"
  },
  {
    "title": "Mathematics",
    "start_time": "10:30",
    "end_time": "11:30",
    "day_of_week": "Monday"
  }
]

EXAMPLES OF TIME FORMATS TO HANDLE:
- "9:00 AM" → "09:00"
- "2:30 PM" → "14:30"
- "9-10" → "09:00-10:00"
- "9:15-10:45" → "09:15-10:45"
- "14:30" → "14:30-15:30" (add 1 hour if no end time)
- "9 AM" → "09:00-10:00" (add 1 hour)

Be extremely precise with times - this is critical for calendar accuracy!"""

    async def process_calendar_image(self, image_data: bytes, user_id: str) -> Dict[str, Any]:
        """
        Process calendar image and extract events using Google Gemini

        Args:
            image_data: Raw image bytes
            user_id: User identifier for logging (works for both WhatsApp and Telegram)

        Returns:
            Dict containing extracted events and metadata
        """
        try:
            print(f"🔍 Processing image for {user_id}, size: {len(image_data)} bytes")

            # Create simple prompt
            prompt = self.create_extraction_prompt({})
            print(f"🔍 Created prompt: {prompt[:100]}...")

            # Process image with Gemini
            print("🔍 Calling Gemini API...")
            response = await self._call_gemini_api(image_data, prompt)
            print(f"🔍 Gemini response length: {len(response)} characters")

            if not response or len(response.strip()) == 0:
                print("❌ Empty response from Gemini API")
                return {
                    "success": False,
                    "events": [],
                    "event_count": 0,
                    "error": "Empty response from Gemini API",
                    "user_id": user_id
                }

            # Parse raw events (no dates yet)
            print("🔍 Parsing Gemini response...")
            raw_events = self._parse_gemini_response(response)
            print(f"🔍 Found {len(raw_events)} raw events")

            if raw_events:
                print("📋 Sample raw events:")
                for i, event in enumerate(raw_events[:3], 1):
                    print(f"  {i}. {event.get('title', 'N/A')} - {event.get('day_of_week', 'N/A')} {event.get('start_time', 'N/A')}")
                if len(raw_events) > 3:
                    print(f"  ... and {len(raw_events) - 3} more events")
            else:
                print("❌ No valid events parsed from Gemini response")
                print(f"Raw response: {response[:500]}...")

            # Post-process and validate times for accuracy
            print("🔍 Validating and correcting time extractions...")
            validated_events = self._post_process_times(raw_events)
            print(f"🔍 Time validation complete: {len(validated_events)} events")

            # Calculate actual dates in Python
            print("🔍 Calculating event dates...")
            processed_events = self.calculate_event_dates(validated_events)
            print(f"🔍 Created {len(processed_events)} processed events with dates")

            if processed_events:
                print("📅 Sample processed events:")
                for i, event in enumerate(processed_events[:3], 1):
                    print(f"  {i}. {event.get('title', 'N/A')} - {event.get('date', 'N/A')} ({event.get('day_of_week', 'N/A')}) {event.get('start_time', 'N/A')}")

            result = {
                "success": len(processed_events) > 0,
                "events": processed_events,
                "event_count": len(processed_events),
                "user_id": user_id
            }

            print(f"✅ Processing complete! Success: {result['success']}, Events: {len(result['events'])}")
            return result

        except Exception as e:
            print(f"❌ Error in process_calendar_image: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "events": [],
                "event_count": 0,
                "error": str(e),
                "user_id": user_id
            }

    async def _call_gemini_api(self, image_data: bytes, prompt: str) -> str:
        """Make API call to Google Gemini"""
        try:
            # Convert image to PIL Image for Gemini
            image = Image.open(io.BytesIO(image_data))
            print(f"🔍 Image loaded successfully, size: {image.size}")

            # Create the request
            print("🔍 Sending request to Gemini API...")
            response = self.model.generate_content(
                [prompt, image],
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,  # Low temperature for consistent extraction
                    max_output_tokens=2048,
                    response_mime_type="application/json"
                )
            )

            print(f"🔍 Gemini API response received, type: {type(response)}")

            # Get the response text
            if hasattr(response, 'text'):
                response_text = response.text
                print(f"🔍 Response text length: {len(response_text)}")
                print(f"🔍 Response text preview: {response_text[:200]}...")
                return response_text
            else:
                print(f"❌ No text attribute in response: {dir(response)}")
                return ""

        except Exception as e:
            print(f"❌ Error in _call_gemini_api: {str(e)}")
            import traceback
            traceback.print_exc()
            return ""

    def _parse_gemini_response(self, response_text: str) -> List[Dict[str, Any]]:
        """Parse and validate Gemini response with robust error handling"""
        try:
            # Clean the response text
            original_response = response_text
            response_text = response_text.strip()

            # Remove any markdown formatting if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            response_text = response_text.strip()

            print(f"🔍 Attempting to parse response: {response_text[:100]}...")

            # First, try to parse JSON normally
            try:
                events = json.loads(response_text)
                print(f"✅ JSON parsed successfully on first try!")
            except json.JSONDecodeError as e:
                error_msg = str(e)
                print(f"❌ Initial JSON parsing failed: '{error_msg}'")
                print(f"🔧 Attempting to fix truncated JSON...")

                # Check if this is a truncation error - be more flexible with the check
                truncation_indicators = [
                    "Expecting value",
                    "Expecting ',' delimiter",
                    "Unterminated string",
                    "Expecting property name"
                ]

                is_truncation = any(indicator in error_msg for indicator in truncation_indicators)
                print(f"🔍 Error message contains truncation indicator: {is_truncation}")

                if is_truncation:
                    print("🔧 Detected JSON truncation - attempting repair...")

                    # Find all closing braces and find the last complete JSON object
                    brace_positions = []
                    for i, char in enumerate(response_text):
                        if char == '}':
                            brace_positions.append(i)

                    print(f"🔍 Found {len(brace_positions)} closing braces")

                    if brace_positions:
                        # Try each potential truncation point
                        for last_brace_pos in reversed(brace_positions[-5:]):  # Try last 5 braces
                            try:
                                # Take everything up to and including this brace, then close the array
                                fixed_response = response_text[:last_brace_pos + 1] + "\n]"
                                print(f"🔧 Trying to fix at position {last_brace_pos}")
                                events = json.loads(fixed_response)
                                print(f"✅ Successfully fixed JSON by closing at position {last_brace_pos}")
                                print(f"🔍 Fixed response ends with: '...{fixed_response[-50:]}'")
                                break
                            except json.JSONDecodeError as fix_error:
                                print(f"❌ Fix attempt failed at position {last_brace_pos}: {str(fix_error)}")
                                continue
                        else:
                            print("❌ Could not fix truncated JSON with any truncation point")
                            print(f"❌ Last fix attempt error: {str(fix_error) if 'fix_error' in locals() else 'Unknown'}")
                            return []
                    else:
                        print("❌ No closing braces found to fix truncation")
                        return []
                else:
                    print(f"❌ Unfixable JSON error: {error_msg}")
                    print(f"❌ Full response for debugging: {response_text[-200:]}")
                    return []

            # Validate structure
            if not isinstance(events, list):
                print(f"❌ Gemini response is not a list: {type(events)}")
                return []

            print(f"✅ Found {len(events)} events in Gemini response")

            validated_events = []
            for i, event in enumerate(events):
                if self._validate_event_structure(event):
                    validated_events.append(event)
                else:
                    print(f"⚠️  Event {i+1} failed validation: {event}")

            print(f"✅ Total validated events: {len(validated_events)}")
            return validated_events

        except Exception as e:
            print(f"❌ Unexpected error parsing Gemini response: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def _validate_event_structure(self, event: Dict[str, Any]) -> bool:
        """Validate individual event structure"""
        required_fields = ["title", "start_time", "day_of_week"]

        # Check required fields
        for field in required_fields:
            if field not in event or not event[field]:
                return False

        # Validate start_time format (HH:MM)
        try:
            datetime.strptime(event["start_time"], "%H:%M")
        except ValueError:
            return False

        # Validate end_time format if provided (HH:MM)
        if event.get("end_time"):
            try:
                datetime.strptime(event["end_time"], "%H:%M")
            except ValueError:
                return False

        return True

    def _post_process_times(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Post-process and validate time extractions for accuracy"""
        processed_events = []

        for event in events:
            processed_event = event.copy()

            # Validate and fix start_time
            start_time = event.get('start_time', '')
            if start_time:
                processed_event['start_time'] = self._normalize_time_format(start_time)

            # Validate and fix end_time if present
            end_time = event.get('end_time', '')
            if end_time:
                processed_event['end_time'] = self._normalize_time_format(end_time)
            elif start_time:
                # Estimate end time if not provided
                processed_event['end_time'] = self._estimate_end_time(start_time)

            processed_events.append(processed_event)

        return processed_events

    def _normalize_time_format(self, time_str: str) -> str:
        """Normalize time format to HH:MM"""
        if not time_str:
            return "09:00"  # Default fallback

        time_str = time_str.strip()

        # Handle time ranges first (e.g., "9-10", "9:00-10:30")
        if '-' in time_str and time_str.count('-') == 1:
            parts = time_str.split('-')
            if len(parts) == 2:
                start_part = parts[0].strip()
                end_part = parts[1].strip()

                # Check if this is actually a time with minutes (like "9-30" meaning "9:30")
                if self._is_likely_minutes_format(start_part, end_part):
                    # This is probably "H-MM" format, not a range
                    return self._normalize_single_time(time_str)

                # Normalize both parts
                start_normalized = self._normalize_single_time(start_part)
                end_normalized = self._normalize_single_time(end_part)

                # If both are valid times, return range
                if ':' in start_normalized and ':' in end_normalized:
                    return f"{start_normalized}-{end_normalized}"
                # If only start is valid, assume it's a range like "9-10" meaning "9:00-10:00"
                elif ':' in start_normalized and not ':' in end_part:
                    try:
                        end_hour = int(end_part)
                        return f"{start_normalized}-{end_hour:02d}:00"
                    except ValueError:
                        pass

        # Handle single time
        return self._normalize_single_time(time_str)

    def _is_likely_minutes_format(self, start_part: str, end_part: str) -> bool:
        """Check if H-MM format is more likely than H-H range"""
        try:
            start_hour = int(start_part)
            end_minutes = int(end_part)

            # If start is a reasonable hour (1-12) and end is reasonable minutes (0-59)
            # and end is much smaller than start (typical for minutes), it's likely H:MM
            # But exclude common time ranges like 9-10, 10-11, etc.
            if (1 <= start_hour <= 12) and (0 <= end_minutes <= 59):
                # If the end_minutes looks like it could be the next hour, it's probably a range
                # For example, 9-10, 10-11, 11-12 are common time ranges
                if end_minutes == start_hour + 1:
                    return False  # This is likely a time range, not H:MM
                else:
                    return True  # This is likely H:MM format

        except ValueError:
            pass

        return False

    def _normalize_single_time(self, time_str: str) -> str:
        """Normalize a single time to HH:MM"""
        # Handle "H:MM AM/PM" format first (must come before "H:MM" format)
        if ':' in time_str and any(period in time_str.upper() for period in ['AM', 'PM']):
            parts = time_str.split(':')
            if len(parts) == 2:
                try:
                    hour = int(parts[0].strip())
                    minute_part = parts[1].strip()

                    # Extract minute and period
                    if ' ' in minute_part:
                        minute_str, period = minute_part.split(' ', 1)
                        period = period.upper()
                    else:
                        minute_str = minute_part
                        period = 'AM'  # Default if no period specified

                    minute = int(minute_str)

                    # Convert 12-hour to 24-hour
                    if period == 'PM' and hour != 12:
                        hour += 12
                    elif period == 'AM' and hour == 12:
                        hour = 0

                    return "{:02d}:{:02d}".format(hour, minute)
                except ValueError:
                    pass

        # Handle "H:MM" format (without AM/PM)
        if ':' in time_str:
            parts = time_str.split(':')
            if len(parts) == 2:
                try:
                    hour = int(parts[0].strip())
                    minute = int(parts[1].strip())
                    return "{:02d}:{:02d}".format(hour, minute)
                except ValueError:
                    pass

        # Handle "H AM/PM" format (without minutes)
        if time_str.upper().endswith(('AM', 'PM')):
            time_part = time_str[:-2].strip()
            period = time_str[-2:].upper()

            try:
                hour = int(time_part)
                minute = 0

                if period == 'PM' and hour != 12:
                    hour += 12
                elif period == 'AM' and hour == 12:
                    hour = 0

                return "{:02d}:{:02d}".format(hour, minute)
            except ValueError:
                pass

        # Handle "H" format (just hour)
        try:
            hour = int(time_str)
            return "{:02d}:{:02d}".format(hour, 0)
        except ValueError:
            pass

        # If all else fails, return default
        return "09:00"

    def _estimate_end_time(self, start_time: str) -> str:
        """Estimate end time based on start time and typical class duration"""
        try:
            hour, minute = map(int, start_time.split(':'))

            # Add 1 hour for most classes (typical duration)
            hour += 1

            # Handle hour overflow
            if hour >= 24:
                hour = hour - 24

            return "{:02d}:{:02d}".format(hour, minute)

        except (ValueError, IndexError):
            return "10:00"  # Default fallback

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

    def format_events_for_confirmation(self, events: List[Dict[str, Any]]) -> str:
        """Format events for user confirmation display"""
        if not events:
            return "No events found."

        try:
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
                formatted.append("📅 This week:")
                for event in this_week_events:
                    event_date = datetime.strptime(event["date"], "%Y-%m-%d").date()
                    if event_date == today:
                        date_str = "Today"
                    else:
                        # Safe date formatting without strftime
                        date_str = f"{event_date.day}"

                    # Safe time formatting without strftime
                    start_time = event["start_time"]
                    if len(start_time) >= 5:
                        hour = int(start_time[:2])
                        minute = start_time[3:5]
                        if hour == 0:
                            time_display = f"12:{minute} AM"
                        elif hour < 12:
                            time_display = f"{hour}:{minute} AM"
                        elif hour == 12:
                            time_display = f"12:{minute} PM"
                        else:
                            time_display = f"{hour-12}:{minute} PM"
                    else:
                        time_display = start_time

                    if event.get("end_time"):
                        end_time = event["end_time"]
                        if len(end_time) >= 5:
                            hour = int(end_time[:2])
                            minute = end_time[3:5]
                            if hour == 0:
                                end_display = f"12:{minute} AM"
                            elif hour < 12:
                                end_display = f"{hour}:{minute} AM"
                            elif hour == 12:
                                end_display = f"12:{minute} PM"
                            else:
                                end_display = f"{hour-12}:{minute} PM"
                        else:
                            end_display = end_time
                        time_display = f"{time_display}-{end_display}"

                    formatted.append(f"📚 {event['title']} - {date_str}, {time_display}")

            # Format next week events
            if next_week_events:
                formatted.append("\n📅 Next week (carried over):")
                for event in next_week_events:
                    event_date = datetime.strptime(event["date"], "%Y-%m-%d").date()
                    # Safe date formatting without strftime
                    date_str = f"{event_date.day}"

                    # Safe time formatting without strftime
                    start_time = event["start_time"]
                    if len(start_time) >= 5:
                        hour = int(start_time[:2])
                        minute = start_time[3:5]
                        if hour == 0:
                            time_display = f"12:{minute} AM"
                        elif hour < 12:
                            time_display = f"{hour}:{minute} AM"
                        elif hour == 12:
                            time_display = f"12:{minute} PM"
                        else:
                            time_display = f"{hour-12}:{minute} PM"
                    else:
                        time_display = start_time

                    if event.get("end_time"):
                        end_time = event["end_time"]
                        if len(end_time) >= 5:
                            hour = int(end_time[:2])
                            minute = end_time[3:5]
                            if hour == 0:
                                end_display = f"12:{minute} AM"
                            elif hour < 12:
                                end_display = f"{hour}:{minute} AM"
                            elif hour == 12:
                                end_display = f"12:{minute} PM"
                            else:
                                end_display = f"{hour-12}:{minute} PM"
                        else:
                            end_display = end_time
                        time_display = f"{time_display}-{end_display}"

                    formatted.append(f"📚 {event['title']} - {date_str}, {time_display}")

            return "\n".join(formatted)

        except Exception as e:
            print(f"❌ Error in format_events_for_confirmation: {str(e)}")
            # Fallback simple formatting
            simple_formatted = []
            for event in events[:10]:  # Limit to first 10 events
                title = event.get('title', 'Unknown')
                day = event.get('day_of_week', 'Unknown')
                start = event.get('start_time', 'Unknown')
                simple_formatted.append(f"📚 {title} - {day}, {start}")

            if len(events) > 10:
                simple_formatted.append(f"... and {len(events) - 10} more events")

            return "\n".join(simple_formatted)

# Global processor instance
gemini_processor = GeminiProcessor()
