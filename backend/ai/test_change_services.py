from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings
from google.genai import types as genai_types

from .change_services import (
    ChangeComparisonResult,
    DetectedChange,
    compare_message_with_agreed_brief,
)
from .services import GeminiConfigError, GeminiServiceError


SAMPLE_BRIEF_CONTENT = {
    "goal": "Create a simple, modern logo for Meera's cake shop.",
    "deliverables": ["Cake shop logo (SVG and PNG)"],
    "features": ["Minimalist cupcake icon"],
    "out_of_scope": ["Print stationery"],
    "materials": ["Brand name and colour preferences from client"],
    "deadline": "2027-01-20",
    "price": "INR 5000",
    "revisions": "2",
    "done_tests": ["Logo delivered as SVG and PNG, approved by client"],
    "open_points": [],
    "workflow_steps": ["Concept sketch", "Client feedback", "Final delivery"],
}


class CompareMessageWithAgreedBriefTests(SimpleTestCase):
    @override_settings(GEMINI_API_KEY="")
    def test_missing_api_key_raises_config_error(self):
        with self.assertRaises(GeminiConfigError):
            compare_message_with_agreed_brief(
                "Can you also do a menu card?",
                SAMPLE_BRIEF_CONTENT,
            )

    @override_settings(GEMINI_API_KEY="test-key")
    def test_blank_raw_text_returns_empty_without_calling_gemini(self):
        with patch("ai.change_services.genai.Client") as mock_client_cls:
            result = compare_message_with_agreed_brief("   \n  ", SAMPLE_BRIEF_CONTENT)

        self.assertEqual(result, [])
        mock_client_cls.assert_not_called()

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.8-flash")
    @patch("ai.change_services.genai.Client")
    def test_returns_verified_changes_and_checks_gemini_config(self, mock_client_cls):
        raw_text = (
            "Can you also do a menu card? "
            "Actually skip the minimalist cupcake icon, "
            "change the deadline to 2027-01-25, "
            "and I need everything by tomorrow morning."
        )
        mock_response = SimpleNamespace(
            parsed=ChangeComparisonResult(
                changes=[
                    DetectedChange(
                        change_type="added",
                        summary="Client requested an additional menu card.",
                        quote="Can you also do a menu card?",
                    ),
                    DetectedChange(
                        change_type="removed",
                        summary="Client asked to drop the minimalist cupcake icon.",
                        quote="skip the minimalist cupcake icon",
                    ),
                    DetectedChange(
                        change_type="changed",
                        summary="Client changed the deadline to 2027-01-25.",
                        quote="change the deadline to 2027-01-25",
                    ),
                    DetectedChange(
                        change_type="conflict",
                        summary="Requesting delivery by tomorrow morning conflicts with the agreed timeline.",
                        quote="I need everything by tomorrow morning.",
                    ),
                ]
            ),
            text=None,
        )
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_cls.return_value = mock_client

        result = compare_message_with_agreed_brief(raw_text, SAMPLE_BRIEF_CONTENT)

        self.assertEqual(
            result,
            [
                {
                    "change_type": "added",
                    "summary": "Client requested an additional menu card.",
                    "quote": "Can you also do a menu card?",
                },
                {
                    "change_type": "removed",
                    "summary": "Client asked to drop the minimalist cupcake icon.",
                    "quote": "skip the minimalist cupcake icon",
                },
                {
                    "change_type": "changed",
                    "summary": "Client changed the deadline to 2027-01-25.",
                    "quote": "change the deadline to 2027-01-25",
                },
                {
                    "change_type": "conflict",
                    "summary": "Requesting delivery by tomorrow morning conflicts with the agreed timeline.",
                    "quote": "I need everything by tomorrow morning.",
                },
            ],
        )

        mock_client_cls.assert_called_once()
        client_kwargs = mock_client_cls.call_args.kwargs
        self.assertEqual(client_kwargs["http_options"].timeout, 45000)

        gen_kwargs = mock_client.models.generate_content.call_args.kwargs
        self.assertEqual(gen_kwargs["model"], "gemini-3.8-flash")
        self.assertEqual(
            gen_kwargs["config"].thinking_config.thinking_level,
            genai_types.ThinkingLevel.LOW,
        )
        self.assertIn("<agreed_brief>", gen_kwargs["contents"])
        self.assertIn("<client_message>", gen_kwargs["contents"])

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_empty_changes_list_returns_empty_list(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=ChangeComparisonResult(changes=[]),
            text=None,
        )
        mock_client_cls.return_value = mock_client

        result = compare_message_with_agreed_brief(
            "Sounds good, looking forward to the logo!",
            SAMPLE_BRIEF_CONTENT,
        )
        self.assertEqual(result, [])

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_filters_out_non_exact_quotes_and_keeps_valid_ones(self, mock_client_cls):
        raw_text = "Can you also do a menu card?"
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=ChangeComparisonResult(
                changes=[
                    DetectedChange(
                        change_type="added",
                        summary="Client requested a menu card.",
                        quote="Can you also do a menu card?",
                    ),
                    DetectedChange(
                        change_type="added",
                        summary="Case mismatch should fail exact substring check.",
                        quote="can you also do a menu card?",
                    ),
                    DetectedChange(
                        change_type="changed",
                        summary="Hallucinated quote.",
                        quote="Change the price to 2000",
                    ),
                ]
            ),
            text=None,
        )
        mock_client_cls.return_value = mock_client

        result = compare_message_with_agreed_brief(raw_text, SAMPLE_BRIEF_CONTENT)
        self.assertEqual(
            result,
            [
                {
                    "change_type": "added",
                    "summary": "Client requested a menu card.",
                    "quote": "Can you also do a menu card?",
                }
            ],
        )

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_all_quotes_invalid_raises_service_error(self, mock_client_cls):
        raw_text = "Can you also do a menu card?"
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=ChangeComparisonResult(
                changes=[
                    DetectedChange(
                        change_type="added",
                        summary="Client requested a brochure.",
                        quote="Please add a brochure",
                    )
                ]
            ),
            text=None,
        )
        mock_client_cls.return_value = mock_client

        with self.assertRaises(GeminiServiceError):
            compare_message_with_agreed_brief(raw_text, SAMPLE_BRIEF_CONTENT)

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_json_text_fallback_validates_with_pydantic(self, mock_client_cls):
        raw_text = "Please include a social media banner."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=None,
            text='{"changes": [{"change_type": "added", "summary": "Add social media banner.", "quote": "include a social media banner"}]}',
        )
        mock_client_cls.return_value = mock_client

        result = compare_message_with_agreed_brief(raw_text, SAMPLE_BRIEF_CONTENT)
        self.assertEqual(
            result,
            [
                {
                    "change_type": "added",
                    "summary": "Add social media banner.",
                    "quote": "include a social media banner",
                }
            ],
        )

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_invalid_json_or_empty_response_raises_service_error(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=None,
            text='{"changes": [{"change_type": "invalid_type", "summary": "x", "quote": "y"}]}',
        )
        with self.assertRaises(GeminiServiceError):
            compare_message_with_agreed_brief("Some message", SAMPLE_BRIEF_CONTENT)

        mock_client.models.generate_content.return_value = SimpleNamespace(
            parsed=None,
            text="",
        )
        with self.assertRaises(GeminiServiceError):
            compare_message_with_agreed_brief("Some message", SAMPLE_BRIEF_CONTENT)

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("ai.change_services.genai.Client")
    def test_timeout_raises_service_error(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = TimeoutError("timed out")
        mock_client_cls.return_value = mock_client

        with self.assertRaises(GeminiServiceError):
            compare_message_with_agreed_brief("Some message", SAMPLE_BRIEF_CONTENT)
