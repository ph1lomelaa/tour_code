import unittest
from datetime import date

import httpx

from app.queue.tasks.dispatch import _extract_business_error
from app.services.partner_payload_builder import _build_base_input
from app.services.tour_dates import TourDateError, normalize_tour_dates

TODAY = date(2026, 12, 8)


class TourDatesTests(unittest.TestCase):
    def test_normalizes(self):
        cases = [
            ("09.12.2026", "16.12.2026", ("09.12.2026", "16.12.2026", 8)),
            ("09.12.2026", "16122026", ("09.12.2026", "16.12.2026", 8)),
            ("28/11/2026", "04/12/2026", ("28.11.2026", "04.12.2026", 7)),
            ("15.11.26", "22.11.26", ("15.11.2026", "22.11.2026", 8)),
            ("07.09", "14.09", ("07.09.2026", "14.09.2026", 8)),
            ("28.12.2026", "04.01", ("28.12.2026", "04.01.2027", 8)),
            (" 9.12.2026 ", "16-12-2026", ("09.12.2026", "16.12.2026", 8)),
        ]
        for start, end, expected in cases:
            with self.subTest(start=start, end=end):
                self.assertEqual(normalize_tour_dates(start, end, today=TODAY), expected)

    def test_rejects(self):
        cases = [
            ("", "16.12.2026"),
            ("09.12.2026", ""),
            ("09.12.2026", "1612202"),
            ("09.12.2026", "32.12.2026"),
            ("16.12.2026", "09.12.2026"),
            ("09.12.2026", "16.12.2027"),
            ("завтра", "16.12.2026"),
        ]
        for start, end in cases:
            with self.subTest(start=start, end=end):
                with self.assertRaises(TourDateError):
                    normalize_tour_dates(start, end, today=TODAY)

    def test_payload_builder_fixes_and_refuses_dates(self):
        base = _build_base_input(
            {"tour": {"date_start": "09.12.2026", "date_end": "16122026", "days": 1, "route": "ALA-MED"}}
        )
        self.assertEqual(base["q_date_to"], "16.12.2026")
        self.assertEqual(base["q_days"], "8")

        with self.assertRaises(TourDateError):
            _build_base_input({"tour": {"date_start": "09.12.2026", "date_end": "abc", "route": "ALA-MED"}})

    def test_russian_fatal_error_is_business_error(self):
        html = "<div class='err'>Фатальная ошибка: Month '-1' out of range 0..11 at kamkor.pm line 982</div>"
        error = _extract_business_error(httpx.Response(200, text=html))
        self.assertIn("out of range", error or "")


if __name__ == "__main__":
    unittest.main()
