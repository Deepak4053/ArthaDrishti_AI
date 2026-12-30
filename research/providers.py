"""Normalized interface for a local research dashboard. No persistence or fallback."""
import asyncio
import json
from datetime import date, datetime
from typing import Protocol

from pydantic import BaseModel, Field


class Quote(BaseModel):
    price: float = Field(gt=0, allow_inf_nan=False)
    previous: float = Field(gt=0, allow_inf_nan=False)
    timestamp: str = Field(min_length=1)


class Close(BaseModel):
    date: date
    price: float = Field(gt=0, allow_inf_nan=False)


class MarketProvider(Protocol):
    label: str
    async def quote(self, symbol: str) -> Quote: ...
    async def history(self, symbol: str, months: int) -> list[Close]: ...


async def invoke(url, tool, params):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with asyncio.timeout(55):
        async with streamable_http_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = await session.call_tool(tool, params)
    if response.isError:
        raise ValueError("Tool failed")
    data = response.structuredContent
    if data is None:
        data = json.loads(next(c.text for c in response.content if c.type == "text"))
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Invalid provider response")
    return data


def trading_date(value):
    for pattern in ("%Y-%m-%d", "%d-%b-%Y", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            continue
    raise ValueError("Unknown trading date format")


class NSE:
    label = "NSE MCP · CM Market (delayed) + Bhavcopy (daily closes)"
    cm = "https://mcp.nseindia.in/cmmkt/mcp"
    bhav = "https://mcp.nseindia.in/bhavcopy/cm/mcp"

    def __init__(self, call=invoke):
        self.call = call

    async def quote(self, symbol):
        result = await self.call(self.cm, "cm_get_stock_quote", {"symbol": symbol})
        stock = result["stock"]
        if stock["symbol"] != symbol or stock["series"] != "EQ":
            raise ValueError("No matching EQ quote")
        return Quote(price=stock["lastTradedPrice"], previous=stock["preClosePrice"],
                     timestamp=stock.get("latestTimestamp") or result["updatedAt"])

    async def history(self, symbol, months):
        result = await self.call(self.bhav, "get_stock_history",
                                 {"symbol": symbol, "months": months, "endDate": "today"})
        if result["symbol"] != symbol:
            raise ValueError("Unexpected symbol")
        points = [Close(date=trading_date(r["date"]), price=r["close"])
                  for r in result["data"] if r["symbol"] == symbol and r["series"] == "EQ"]
        if len(points) < 2 or len({p.date for p in points}) != len(points):
            raise ValueError("Insufficient or duplicate observations")
        return sorted(points, key=lambda p: p.date)


# Register licensed adapters here. Invalid choices must never fall back to NSE.
PROVIDERS = {"nse": NSE}


def provider(name: str) -> MarketProvider:
    if name not in PROVIDERS:
        raise ValueError("Unknown research provider: " + name)
    return PROVIDERS[name]()
