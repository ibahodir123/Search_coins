"""Utilities for interacting with the MEXC spot REST API."""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Dict, Iterable, List, Optional
from urllib.parse import urlencode

import requests


class MEXCAPIError(RuntimeError):
    """Raised when the MEXC API returns an error response."""


class MEXCClient:
    """Simple REST client for the MEXC spot market API.

    The client supports both public and signed endpoints. Only a small subset of
    the API surface required for the application is implemented.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        base_url: str = "https://api.mexc.com",
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_secret = api_secret
        self.session = session or requests.Session()
        if api_key:
            self.session.headers.update({"X-MEXC-APIKEY": api_key})

    # ------------------------------------------------------------------
    # Core request helpers
    # ------------------------------------------------------------------
    def _sign_params(self, params: Dict[str, object]) -> Dict[str, object]:
        if not self.api_secret:
            raise MEXCAPIError("API secret is required for signed requests")
        query = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params = dict(params)
        signed_params["signature"] = signature
        return signed_params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, object]] = None,
        signed: bool = False,
    ) -> Dict:
        params = dict(params or {})
        if signed:
            params.setdefault("timestamp", int(time.time() * 1000))
            params = self._sign_params(params)

        url = f"{self.base_url}{path}"
        response = self.session.request(method, url, params=params, timeout=10)
        if not response.ok:
            message = response.text
            try:
                payload = response.json()
                message = payload.get("msg") or payload.get("message") or message
            except ValueError:
                pass
            raise MEXCAPIError(f"API request failed ({response.status_code}): {message}")

        try:
            return response.json()
        except ValueError as exc:  # pragma: no cover - defensive programming
            raise MEXCAPIError("Unable to decode JSON response") from exc

    # ------------------------------------------------------------------
    # Public endpoints
    # ------------------------------------------------------------------
    def get_exchange_info(self) -> Dict:
        """Return metadata about symbols available on the exchange."""

        return self._request("GET", "/api/v3/exchangeInfo")

    def get_symbols(self, quote_assets: Optional[Iterable[str]] = None) -> List[str]:
        """Return a list of active trading symbols.

        Args:
            quote_assets: Optional iterable of quote assets (e.g. ["USDT"]). If
                provided, only symbols with matching quote assets are returned.
        """

        info = self.get_exchange_info()
        symbols = []
        allowed_quotes = {asset.upper() for asset in quote_assets} if quote_assets else None
        for symbol_info in info.get("symbols", []):
            if symbol_info.get("status") != "TRADING":
                continue
            if allowed_quotes and symbol_info.get("quoteAsset") not in allowed_quotes:
                continue
            symbols.append(symbol_info["symbol"])
        return sorted(symbols)

    def get_klines(
        self,
        symbol: str,
        interval: str = "1h",
        limit: int = 200,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[Dict[str, float]]:
        """Return historical OHLCV candles for a trading symbol."""

        params: Dict[str, object] = {"symbol": symbol.upper(), "interval": interval, "limit": limit}
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)

        data = self._request("GET", "/api/v3/klines", params=params)
        candles: List[Dict[str, float]] = []
        for item in data:
            candles.append(
                {
                    "open_time": item[0],
                    "open": float(item[1]),
                    "high": float(item[2]),
                    "low": float(item[3]),
                    "close": float(item[4]),
                    "volume": float(item[5]),
                    "close_time": item[6],
                }
            )
        return candles

    # ------------------------------------------------------------------
    # Private endpoints
    # ------------------------------------------------------------------
    def validate_api_keys(self) -> None:
        """Perform a lightweight signed request to ensure credentials are valid."""

        self._request("GET", "/api/v3/account", signed=True)