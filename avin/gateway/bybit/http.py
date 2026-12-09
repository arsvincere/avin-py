# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import aiohttp
import msgspec

from avin.gateway.bybit.error import BybitHttpError

_BASE_URL = "https://api.bybit.com"
_RECV_WINDOW = 5000
_MSG_DECODER = msgspec.json.Decoder(dict[str, Any])


class BybitHttp:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._session: aiohttp.ClientSession | None = None

    async def open(self) -> None:
        if self._session is not None and not self._session.closed:
            return

        self._session = aiohttp.ClientSession()

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

        self._session = None

    async def fetch_raw_bars(
        self,
        category: str,
        symbol: str,
        interval: str,
        start: int,
        end: int,
        limit: int,
    ) -> list[list[str]]:
        params = {
            "category": category,
            "symbol": symbol,
            "interval": interval,
            "start": str(start),
            "end": str(end),
            "limit": str(limit),
        }
        result = await self._get_public("/v5/market/kline", params)

        return result["list"]

    async def post_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/create", payload)

    async def amend_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/amend", payload)

    async def cancel_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/cancel", payload)

    async def fetch_wallet_balance(
        self, account_type: str
    ) -> list[dict[str, Any]]:
        params = {"accountType": account_type}
        result = await self._get_private("/v5/account/wallet-balance", params)

        return result["list"]

    async def fetch_open_orders(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"category": category}
        if symbol is not None:
            params["symbol"] = symbol
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        result = await self._get_private("/v5/order/realtime", params)

        return result["list"]

    async def fetch_positions(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"category": category}
        if symbol is not None:
            params["symbol"] = symbol
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        result = await self._get_private("/v5/position/list", params)

        return result["list"]

    async def _get_public(
        self,
        endpoint: str,
        params: dict[str, str],
    ) -> dict[str, Any]:
        session = self._require_session()
        query = urlencode(params)
        url = f"{_BASE_URL}{endpoint}"
        if query:
            url = f"{url}?{query}"

        async with session.get(url) as resp:
            raw = await resp.read()

        return _decode_response(raw, endpoint)

    async def _get_private(
        self,
        endpoint: str,
        params: dict[str, str],
    ) -> dict[str, Any]:
        session = self._require_session()
        query = urlencode(params)
        url = f"{_BASE_URL}{endpoint}"
        if query:
            url = f"{url}?{query}"

        headers = self._auth_headers(query)
        async with session.get(url, headers=headers) as resp:
            raw = await resp.read()

        return _decode_response(raw, endpoint)

    async def _post_private(
        self,
        endpoint: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        session = self._require_session()
        body = msgspec.json.encode(payload).decode("utf-8")
        url = f"{_BASE_URL}{endpoint}"
        headers = self._auth_headers(body)
        headers["Content-Type"] = "application/json"

        async with session.post(url, data=body, headers=headers) as resp:
            raw = await resp.read()

        return _decode_response(raw, endpoint)

    def _auth_headers(self, payload: str) -> dict[str, str]:
        if not self._api_key or not self._api_secret:
            raise RuntimeError("Bybit API key and secret are required")

        ts = str(int(time.time() * 1000))
        recv_win = str(_RECV_WINDOW)
        sign_str = f"{ts}{self._api_key}{recv_win}{payload}"
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        return {
            "X-BAPI-API-KEY": self._api_key,
            "X-BAPI-TIMESTAMP": ts,
            "X-BAPI-RECV-WINDOW": recv_win,
            "X-BAPI-SIGN": signature,
        }

    def _require_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            raise RuntimeError("BybitHttp session is not open")

        return self._session


def _decode_response(raw: bytes, endpoint: str) -> dict[str, Any]:
    data = _MSG_DECODER.decode(raw)
    code = int(data["retCode"])
    if code != 0:
        msg = str(data.get("retMsg", "Unknown error"))
        raise BybitHttpError(code, msg, endpoint)

    return data["result"]
