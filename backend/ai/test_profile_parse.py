from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from .profile_parse_services import MAX_PROFILE_TEXT_LENGTH, parse_profile_text
from .schemas import (
    ExtractedCurrency,
    ExtractedDecimalValue,
    ExtractedIntValue,
    ExtractedRateType,
    ExtractedStringItem,
    ProfileParseExtraction,
)
from .services import GeminiConfigError, GeminiServiceError


class ParseProfileTextTests(SimpleTestCase):
    def test_blank_text_raises_value_error(self):
        with patch("ai.profile_parse_services.genai.Client") as mock_client:
            for bad_input in ("", "   \n\t  "):
                with self.subTest(bad_input=repr(bad_input)):
                    with self.assertRaises(ValueError):
                        parse_profile_text(bad_input)
        mock_client.assert_not_called()

    def test_text_over_10000_chars_raises_value_error(self):
        with patch("ai.profile_parse_services.genai.Client") as mock_client:
            with self.assertRaises(ValueError):
                parse_profile_text("a" * (MAX_PROFILE_TEXT_LENGTH + 1))
        mock_client.assert_not_called()

    @override_settings(GEMINI_API_KEY="")
    def test_missing_api_key_raises_config_error(self):
        with self.assertRaises(GeminiConfigError):
            parse_profile_text("Freelance graphic designer. ₹1,200/hr.")

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.8-flash")
    @patch("ai.profile_parse_services.genai.Client")
    def test_gemini_error_raises_service_error(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = genai_errors.APIError(
            500, {"error": {"message": "upstream failure"}}, None
        )
        mock_client_cls.return_value = mock_client

        with self.assertRaises(GeminiServiceError):
            parse_profile_text("Freelance graphic designer. ₹1,200/hr.")

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.8-flash")
    @patch("ai.profile_parse_services.genai.Client")
    def test_valid_extraction_and_low_thinking_config(self, mock_client_cls):
        text = (
            "Freelance graphic designer, 4 years experience. "
            "Services: Brand identity. Tools: Figma, Illustrator. "
            "Rs 1,200/hr, min project ₹5,000. Available 20 hrs/week."
        )
        mock_response = SimpleNamespace(
            parsed=ProfileParseExtraction(
                skills=[ExtractedStringItem(value="Graphic design", quote="graphic designer")],
                services=[ExtractedStringItem(value="Brand identity", quote="Brand identity")],
                tools=[
                    ExtractedStringItem(value="Figma", quote="Figma"),
                    ExtractedStringItem(value="Illustrator", quote="Illustrator"),
                ],
                rate_type=ExtractedRateType(value="hourly", quote="Rs 1,200/hr"),
                hourly_rate=ExtractedDecimalValue(value=1200.0, quote="Rs 1,200/hr"),
                min_project_price=ExtractedDecimalValue(value=5000.0, quote="min project ₹5,000"),
                currency=ExtractedCurrency(value="INR", quote="Rs 1,200/hr"),
                weekly_available_hours=ExtractedIntValue(value=20, quote="Available 20 hrs/week"),
            )
        )
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_cls.return_value = mock_client

        result = parse_profile_text(text)

        self.assertEqual(
            result["proposed_profile"],
            {
                "skills": ["Graphic design"],
                "services": ["Brand identity"],
                "tools": ["Figma", "Illustrator"],
                "rate_type": "hourly",
                "hourly_rate": "1200.00",
                "min_project_price": "5000.00",
                "currency": "INR",
                "weekly_available_hours": 20,
            },
        )
        self.assertEqual(result["warnings"], [])

        call_kwargs = mock_client.models.generate_content.call_args.kwargs
        self.assertEqual(call_kwargs["model"], "gemini-3.8-flash")
        self.assertIn("<profile_text>", call_kwargs["contents"])
        self.assertIn("</profile_text>", call_kwargs["contents"])
        self.assertEqual(
            call_kwargs["config"].thinking_config.thinking_level,
            genai_types.ThinkingLevel.LOW,
        )

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.profile_parse_services.call_gemini_profile_parse")
    def test_real_quote_with_wrong_number_is_dropped(self, mock_gemini):
        text = "Freelance designer. ₹1,200/hr, min project ₹5,000. Available 20 hrs/week."
        mock_gemini.return_value = ProfileParseExtraction(
            hourly_rate=ExtractedDecimalValue(value=1500.0, quote="₹1,200/hr"),
            min_project_price=ExtractedDecimalValue(value=6000.0, quote="min project ₹5,000"),
            weekly_available_hours=ExtractedIntValue(value=30, quote="Available 20 hrs/week"),
        )

        result = parse_profile_text(text)

        self.assertNotIn("hourly_rate", result["proposed_profile"])
        self.assertNotIn("min_project_price", result["proposed_profile"])
        self.assertNotIn("weekly_available_hours", result["proposed_profile"])
        self.assertEqual(result["proposed_profile"], {})
        self.assertTrue(len(result["warnings"]) >= 3)

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.profile_parse_services.call_gemini_profile_parse")
    def test_never_converts_daily_rate_to_hourly_or_invents_skills(self, mock_gemini):
        text = "I charge ₹8,000/day and work 4 hrs/day. Graphic designer."
        mock_gemini.return_value = ProfileParseExtraction(
            skills=[
                ExtractedStringItem(value="Graphic design", quote="Graphic designer"),
                ExtractedStringItem(value="Python", quote="Graphic designer"),
            ],
            hourly_rate=ExtractedDecimalValue(value=1000.0, quote="₹8,000/day"),
            rate_type=ExtractedRateType(value="hourly", quote="₹8,000/day"),
            weekly_available_hours=ExtractedIntValue(value=20, quote="4 hrs/day"),
        )

        result = parse_profile_text(text)

        self.assertEqual(result["proposed_profile"], {"skills": ["Graphic design"]})
        self.assertTrue(any("skills" in w for w in result["warnings"]))

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.profile_parse_services.call_gemini_profile_parse")
    def test_rupee_symbol_and_rs_map_to_inr_and_unknown_fields_omitted(self, mock_gemini):
        text = "UI designer. Rate is Rs. 900/hr."
        mock_gemini.return_value = ProfileParseExtraction(
            skills=[ExtractedStringItem(value="UI design", quote="UI designer")],
            hourly_rate=ExtractedDecimalValue(value=900.0, quote="Rs. 900/hr"),
            currency=ExtractedCurrency(value="Rs.", quote="Rs. 900/hr"),
        )

        result = parse_profile_text(text)

        self.assertEqual(
            result["proposed_profile"],
            {
                "skills": ["UI design"],
                "hourly_rate": "900.00",
                "currency": "INR",
            },
        )
        self.assertNotIn("min_project_price", result["proposed_profile"])
        self.assertNotIn("weekly_available_hours", result["proposed_profile"])
        self.assertNotIn("tools", result["proposed_profile"])
        self.assertNotIn("services", result["proposed_profile"])
