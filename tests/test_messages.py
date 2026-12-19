import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from main import (
    MAX_MESSAGE_LENGTH,
    format_message,
    is_evening_announcement_day,
    parse_time,
    get_time_window,
    is_within_time_window,
    is_past_time_window,
    get_time_window_str,
    has_message_for_slot_today,
    generate_execution_id,
)


class TimeWindowTests(unittest.TestCase):
    def test_parse_time_parses_hhmm_format(self):
        time_obj = parse_time("07:30")
        self.assertEqual(time_obj.hour, 7)
        self.assertEqual(time_obj.minute, 30)

    def test_get_time_window_returns_correct_times_for_morning(self):
        start, end = get_time_window("morning")
        self.assertEqual(str(start), "07:00:00")
        self.assertEqual(str(end), "08:00:00")

    def test_get_time_window_returns_correct_times_for_evening(self):
        start, end = get_time_window("evening")
        self.assertEqual(str(start), "18:00:00")
        self.assertEqual(str(end), "18:30:00")

    def test_is_within_time_window_detects_current_time_in_window(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 7, 30, tzinfo=timezone)
        self.assertTrue(is_within_time_window(now, "morning"))

    def test_is_within_time_window_detects_current_time_outside_window(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 9, 0, tzinfo=timezone)
        self.assertFalse(is_within_time_window(now, "morning"))

    def test_is_past_time_window_detects_time_after_window(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 9, 0, tzinfo=timezone)
        self.assertTrue(is_past_time_window(now, "morning"))

    def test_get_time_window_str_returns_formatted_string(self):
        self.assertEqual(get_time_window_str("morning"), "07:00-08:00")
        self.assertEqual(get_time_window_str("evening"), "18:00-18:30")


class FormatMessageTests(unittest.TestCase):
    def test_morning_message_includes_dynamic_evening_window(self):
        message = format_message(
            "Belle journée, Khezia !",
            "morning",
            include_evening_announcement=True,
            evening_window_str="18:00-18:30"
        )

        self.assertIn("18:00-18:30", message)
        self.assertIn("ce soir", message.lower())
        self.assertLessEqual(len(message), MAX_MESSAGE_LENGTH)

    def test_morning_message_without_announcement(self):
        message = format_message("Belle journée, Khezia !", "morning")

        self.assertEqual(message, "Belle journée, Khezia !")
        self.assertNotIn("ce soir", message.lower())

    def test_evening_message_no_announcement(self):
        message = format_message("Bon courage Khezia !", "evening")

        self.assertEqual(message, "Bon courage Khezia !")
        self.assertLessEqual(len(message), MAX_MESSAGE_LENGTH)

    def test_message_truncates_to_max_length(self):
        message = format_message("x" * 500, "evening")

        self.assertEqual(len(message), MAX_MESSAGE_LENGTH)


class EveningAnnouncementTests(unittest.TestCase):
    def test_evening_announcement_schedule_ends_on_december_25(self):
        timezone = ZoneInfo("Indian/Antananarivo")

        self.assertTrue(is_evening_announcement_day(datetime(2026, 12, 25, tzinfo=timezone)))
        self.assertFalse(is_evening_announcement_day(datetime(2026, 12, 26, tzinfo=timezone)))
        self.assertFalse(is_evening_announcement_day(datetime(2026, 11, 30, tzinfo=timezone)))


class HistoryTests(unittest.TestCase):
    def test_has_message_for_slot_today_detects_existing_message(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 10, 0, tzinfo=timezone)
        history = [
            {"date": "2026-12-17T08:00:00+03:00", "text": "Test", "slot": "morning"}
        ]
        self.assertTrue(has_message_for_slot_today(history, "morning", now))

    def test_has_message_for_slot_today_returns_false_for_different_slot(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 10, 0, tzinfo=timezone)
        history = [
            {"date": "2026-12-17T08:00:00+03:00", "text": "Test", "slot": "morning"}
        ]
        self.assertFalse(has_message_for_slot_today(history, "evening", now))

    def test_has_message_for_slot_today_returns_false_for_different_day(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 10, 0, tzinfo=timezone)
        history = [
            {"date": "2026-12-16T08:00:00+03:00", "text": "Test", "slot": "morning"}
        ]
        self.assertFalse(has_message_for_slot_today(history, "morning", now))


class ExecutionIdTests(unittest.TestCase):
    def test_generate_execution_id_returns_unique_ids(self):
        id1 = generate_execution_id()
        id2 = generate_execution_id()
        self.assertNotEqual(id1, id2)
        self.assertIsInstance(id1, str)
        self.assertIsInstance(id2, str)


class ConcurrentExecutionTests(unittest.TestCase):
    def test_has_message_for_slot_today_detects_same_day_same_slot(self):
        """Test that two executions for same day and slot are detected as duplicates."""
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 10, 0, tzinfo=timezone)
        history = [
            {"date": "2026-12-17T07:30:00+03:00", "text": "Morning message", "slot": "morning", "status": "sent"}
        ]
        # First execution should detect the existing message
        self.assertTrue(has_message_for_slot_today(history, "morning", now))
        
        # Different slot should not be detected as duplicate
        self.assertFalse(has_message_for_slot_today(history, "evening", now))

    def test_failed_attempt_does_not_block_retry(self):
        timezone = ZoneInfo("Indian/Antananarivo")
        now = datetime(2026, 12, 17, 10, 0, tzinfo=timezone)
        history = [
            {"date": "2026-12-17T07:30:00+03:00", "text": "Morning message", "slot": "morning", "status": "failed"}
        ]
        self.assertFalse(has_message_for_slot_today(history, "morning", now))


class MessageCoherenceTests(unittest.TestCase):
    def test_morning_message_outside_evening_period_no_announcement(self):
        """Test that morning message outside Dec 1-25 does not announce evening."""
        timezone = ZoneInfo("Indian/Antananarivo")
        
        # November 30 - no evening announcement
        now_nov = datetime(2026, 11, 30, tzinfo=timezone)
        self.assertFalse(is_evening_announcement_day(now_nov))
        
        # December 26 - no evening announcement
        now_dec26 = datetime(2026, 12, 26, tzinfo=timezone)
        self.assertFalse(is_evening_announcement_day(now_dec26))
        
        # December 17 - evening announcement enabled
        now_dec17 = datetime(2026, 12, 17, tzinfo=timezone)
        self.assertTrue(is_evening_announcement_day(now_dec17))


class TimeWindowEdgeCaseTests(unittest.TestCase):
    def test_github_actions_delay_before_window(self):
        """Test behavior when GitHub Actions starts before the time window."""
        timezone = ZoneInfo("Indian/Antananarivo")
        # Morning window is 07:00-08:00
        # If GitHub Actions starts at 06:30
        now = datetime(2026, 12, 17, 6, 30, tzinfo=timezone)
        self.assertFalse(is_within_time_window(now, "morning"))
        self.assertFalse(is_past_time_window(now, "morning"))
    
    def test_github_actions_delay_during_window(self):
        """Test behavior when GitHub Actions starts during the time window."""
        timezone = ZoneInfo("Indian/Antananarivo")
        # Morning window is 07:00-08:00
        # If GitHub Actions starts at 07:30
        now = datetime(2026, 12, 17, 7, 30, tzinfo=timezone)
        self.assertTrue(is_within_time_window(now, "morning"))
        self.assertFalse(is_past_time_window(now, "morning"))
    
    def test_github_actions_delay_after_window(self):
        """Test behavior when GitHub Actions starts after the time window."""
        timezone = ZoneInfo("Indian/Antananarivo")
        # Morning window is 07:00-08:00
        # If GitHub Actions starts at 08:30
        now = datetime(2026, 12, 17, 8, 30, tzinfo=timezone)
        self.assertFalse(is_within_time_window(now, "morning"))
        self.assertTrue(is_past_time_window(now, "morning"))


class MessageLengthTests(unittest.TestCase):
    def test_message_exactly_250_characters(self):
        """Test that message exactly 250 characters is not truncated."""
        message = "x" * 250
        formatted = format_message(message, "evening")
        self.assertEqual(len(formatted), 250)
    
    def test_message_251_characters_truncated(self):
        """Test that message over 250 characters is truncated."""
        message = "x" * 251
        formatted = format_message(message, "evening")
        self.assertEqual(len(formatted), 250)
    
    def test_morning_message_with_announcement_respects_limit(self):
        """Test that morning message with announcement respects 250 character limit."""
        # Create a message that would exceed limit with announcement
        long_message = "x" * 240
        evening_window = "18:00-18:30"
        formatted = format_message(
            long_message,
            "morning",
            include_evening_announcement=True,
            evening_window_str=evening_window
        )
        self.assertLessEqual(len(formatted), MAX_MESSAGE_LENGTH)
        self.assertIn(evening_window, formatted)


if __name__ == "__main__":
    unittest.main()
