from unittest.mock import patch, MagicMock
import pytest
import requests

from tokenwatt.models import ApiModel, GpuOffer
from tokenwatt.fetchers import FetchError
from tokenwatt.fetchers.openrouter import parse_models, fetch_models
from tokenwatt.fetchers.vastai import parse_offers, fetch_offers


class TestOpenRouterParser:
    """Tests for OpenRouter JSON payload parser."""

    def test_parse_models_from_fixture(self, openrouter_trimmed_payload):
        models = parse_models(openrouter_trimmed_payload)
        assert len(models) >= 3
        assert all(isinstance(m, ApiModel) for m in models)

        # Check Llama 3.1 8B Instruct parsing
        m8b = next((m for m in models if m.id == "meta-llama/llama-3.1-8b-instruct"), None)
        assert m8b is not None
        assert m8b.name == "Meta: Llama 3.1 8B Instruct"
        assert m8b.context_length == 131072
        assert isinstance(m8b.price_prompt, float)
        assert isinstance(m8b.price_completion, float)
        assert m8b.price_prompt == pytest.approx(0.000000055)
        assert m8b.price_completion == pytest.approx(0.000000055)

        # Check Llama 3.1 70B Instruct parsing
        m70b = next((m for m in models if m.id == "meta-llama/llama-3.1-70b-instruct"), None)
        assert m70b is not None
        assert m70b.price_prompt == pytest.approx(0.00000072)
        assert m70b.price_completion == pytest.approx(0.00000072)

    def test_parse_models_handles_missing_fields(self):
        # Model with missing pricing and context
        payload = {
            "data": [
                {
                    "id": "test/sparse-model",
                    "name": "Sparse Test Model",
                }
            ]
        }
        models = parse_models(payload)
        assert len(models) == 1
        m = models[0]
        assert m.id == "test/sparse-model"
        assert m.context_length is None
        assert m.price_prompt == pytest.approx(0.0)
        assert m.price_completion == pytest.approx(0.0)

    def test_parse_models_empty_data(self):
        assert parse_models({"data": []}) == []
        assert parse_models({}) == []


class TestOpenRouterFetcher:
    """Tests for OpenRouter fetch_models with mocked network requests."""

    @patch("requests.get")
    def test_fetch_models_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"data": [{"id": "meta-llama/llama-3.1-8b-instruct"}]}
        mock_get.return_value = mock_resp

        data = fetch_models()
        assert "data" in data
        assert len(data["data"]) == 1
        mock_get.assert_called_once()

    @patch("requests.get")
    def test_fetch_models_retries_and_raises_fetch_error(self, mock_get):
        # Configure mock to always fail with a RequestException
        mock_get.side_effect = requests.RequestException("Connection timed out")

        with pytest.raises(FetchError) as exc_info:
            fetch_models(timeout=5, retries=3)

        assert "OpenRouter" in str(exc_info.value) or "timed out" in str(exc_info.value) or "fetch" in str(exc_info.value).lower()
        assert mock_get.call_count == 3


class TestVastAiParser:
    """Tests for Vast.ai JSON payload parser."""

    def test_parse_offers_from_fixture(self, vastai_trimmed_payload):
        offers = parse_offers(vastai_trimmed_payload)
        assert len(offers) == 3
        assert all(isinstance(o, GpuOffer) for o in offers)

        # Offer 1: RTX 4090, 1 GPU, 24576 MB -> 24.0 GB
        o1 = next(o for o in offers if o.id == 101)
        assert o1.gpu_name == "RTX 4090"
        assert o1.num_gpus == 1
        assert o1.gpu_ram_gb == pytest.approx(24.0, abs=0.1)
        assert o1.total_vram_gb == pytest.approx(24.0, abs=0.1)
        assert o1.dph_total == pytest.approx(0.35, abs=1e-4)
        assert o1.reliability == pytest.approx(0.99, abs=1e-4)
        assert o1.geolocation == "US"

        # Offer 2: A100 SXM4, 2 GPUs, 81920 MB -> 80.0 GB each, 160.0 GB total
        o2 = next(o for o in offers if o.id == 102)
        assert o2.gpu_name == "A100 SXM4"
        assert o2.num_gpus == 2
        assert o2.gpu_ram_gb == pytest.approx(80.0, abs=0.1)
        assert o2.total_vram_gb == pytest.approx(160.0, abs=0.1)
        assert o2.dph_total == pytest.approx(1.60, abs=1e-4)

        # Offer 3: None reliability and geolocation
        o3 = next(o for o in offers if o.id == 103)
        assert o3.reliability is None
        assert o3.geolocation is None

    def test_parse_offers_empty_payload(self):
        assert parse_offers({"offers": []}) == []
        assert parse_offers({}) == []


class TestVastAiFetcher:
    """Tests for Vast.ai fetch_offers with mocked network requests."""

    @patch("requests.get")
    def test_fetch_offers_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"offers": [{"id": 101, "gpu_name": "RTX 4090"}]}
        mock_get.return_value = mock_resp

        data = fetch_offers()
        assert "offers" in data
        assert len(data["offers"]) == 1
        mock_get.assert_called_once()

    @patch("requests.get")
    def test_fetch_offers_retries_and_raises_fetch_error(self, mock_get):
        mock_get.side_effect = requests.RequestException("Host unreachable")

        with pytest.raises(FetchError) as exc_info:
            fetch_offers(timeout=5, retries=3)

        assert "Vast" in str(exc_info.value) or "unreachable" in str(exc_info.value) or "fetch" in str(exc_info.value).lower()
        assert mock_get.call_count == 3
