import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from linelift.integrations import NagerDateClient


def test_nager_date_caching_and_loading_indicator() -> None:
    loading_states: list[bool] = []
    client = NagerDateClient(
        timeout=5.0,
        cache_ttl=300,
        on_loading=loading_states.append,
    )

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = [
        {
            "date": "2026-06-12",
            "localName": "Araw ng Kalayaan",
            "name": "Independence Day",
            "countryCode": "PH",
        }
    ]

    mock_http = AsyncMock()
    mock_http.get.return_value = mock_response
    mock_http.__aenter__.return_value = mock_http
    mock_http.__aexit__.return_value = None

    async def run_test() -> None:
        with patch("httpx.AsyncClient", return_value=mock_http):
            first = await client.get_public_holidays(2026, "PH")
            second = await client.get_public_holidays(2026, "PH")

        assert len(first) == 1
        assert first[0].name == "Independence Day"
        assert second == first
        # Second call hits cache, so HTTP GET only runs once
        assert mock_http.get.call_count == 1
        assert loading_states == [True, False]

    asyncio.run(run_test())
