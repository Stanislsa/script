import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from main import (
    MAX_MESSAGE_LENGTH,
    MORNING_ANNOUNCEMENT,
    format_message,
    is_evening_announcement_day,
)


class FormatMessageTests(unittest.TestCase):
    def test_morning_message_announces_evening_send_time_within_limit(self):
        message = format_message(
            "Belle journée, Khezia !",
            "morning",
            include_evening_announcement=True,
        )

        self.assertIn("16 h 30 (heure de Madagascar)", message)
        self.assertIn(MORNING_ANNOUNCEMENT, message)
        self.assertLessEqual(len(message), MAX_MESSAGE_LENGTH)

    def test_morning_message_truncates_generated_text_to_fit_announcement(self):
        message = format_message(
            "x" * 500,
            "morning",
            include_evening_announcement=True,
        )

        self.assertTrue(message.endswith(MORNING_ANNOUNCEMENT))
        self.assertLessEqual(len(message), MAX_MESSAGE_LENGTH)

    def test_morning_message_outside_campaign_does_not_promise_evening_send(self):
        message = format_message("Belle journée, Khezia !", "morning")

        self.assertEqual(message, "Belle journée, Khezia !")
        self.assertNotIn(MORNING_ANNOUNCEMENT, message)

    def test_evening_announcement_schedule_ends_on_december_25_in_madagascar(self):
        timezone = ZoneInfo("Indian/Antananarivo")

        self.assertTrue(is_evening_announcement_day(datetime(2026, 12, 25, tzinfo=timezone)))
        self.assertFalse(is_evening_announcement_day(datetime(2026, 12, 26, tzinfo=timezone)))
        self.assertFalse(is_evening_announcement_day(datetime(2026, 11, 30, tzinfo=timezone)))

    def test_evening_message_is_limited_without_morning_announcement(self):
        message = format_message("x" * 500, "evening")

        self.assertEqual(len(message), MAX_MESSAGE_LENGTH)
        self.assertNotIn(MORNING_ANNOUNCEMENT, message)


if __name__ == "__main__":
    unittest.main()
