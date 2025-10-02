"""Binance API client used by the Streamlit application."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import requests

BINANCE_EXCHANGE_INFO_URL = "https://api.binance.com/api/v3/exchangeInfo"
TIMEOUT_SECONDS = 10


class APIError(RuntimeError):
    """Raised when the Binance API returns an error response."""


@dataclass(frozen=True)
class Symbol:
    symbol: str
    status: str
    baseAsset: str
    quoteAsset: str

    @classmethod
    def from_payload(cls, payload: dict[str, str]) -> "Symbol":
        return cls(
            symbol=payload["symbol"],
            status=payload["status"],
            baseAsset=payload["baseAsset"],
            quoteAsset=payload["quoteAsset"],
        )


def _fetch_exchange_info() -> dict:
    try:
        response = requests.get(BINANCE_EXCHANGE_INFO_URL, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:  # pragma: no cover - network errors
        raise APIError("Unable to fetch exchange information") from exc
    try:
        return response.json()
    except ValueError as exc:
        raise APIError("Unable to decode exchange information") from exc


def get_symbols(quotes: Sequence[str] | Iterable[str]) -> list[dict[str, str]]:
    """Return trading symbols filtered by quote asset.

    Parameters
    ----------
    quotes:
        Sequence of quote assets (e.g. ``("USDT", "BTC")``) to filter the
        symbols returned by Binance.  Only symbols with status ``TRADING`` are
        returned.
    """

    payload = _fetch_exchange_info()
    raw_symbols = payload.get("symbols")
    if not isinstance(raw_symbols, list):
        raise APIError("Unexpected response structure from Binance API")

    normalized_quotes = {quote.upper() for quote in quotes}
    symbols: list[dict[str, str]] = []
    for raw_symbol in raw_symbols:
        try:
            symbol = Symbol.from_payload(raw_symbol)
        except KeyError as exc:  # pragma: no cover - defensive parsing
            raise APIError("Binance API returned malformed symbol payload") from exc

        if symbol.status != "TRADING":
            continue
        if normalized_quotes and symbol.quoteAsset.upper() not in normalized_quotes:
            continue

        symbols.append(
            {
                "symbol": symbol.symbol,
                "baseAsset": symbol.baseAsset,
                "quoteAsset": symbol.quoteAsset,
            }
        )

    if not symbols:
        raise APIError("Binance API returned an empty symbol list")

    return symbols