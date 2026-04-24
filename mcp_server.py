"""
mcp_server.py — MCP-compliant server exposing two tools.

Test with MCP Inspector:
    npx @modelcontextprotocol/inspector python mcp_server.py

The server exposes:
  1. fetch_industry_news  — fetch RSS news for an industry
  2. get_stock_data       — fetch real-time stock metrics
"""
from typing import List
from mcp.server.fastmcp import FastMCP
from tools import fetch_industry_news, get_stock_data

mcp = FastMCP(
    name="MarketIntelTools",
    instructions="Tools for fetching industry news and real-time stock data to support investment research.",
)


@mcp.tool()
def fetch_industry_news_tool(industry: str, num_articles: int = 10) -> str:
    """
    Fetch the latest news articles for a given industry or investment topic.

    Args:
        industry: Industry or topic to search (e.g. 'semiconductor', 'electric vehicle', 'AI', 'banking').
        num_articles: Number of articles to retrieve (1–20, default 10).

    Returns:
        JSON string containing article titles, summaries, sources and publication dates.
    """
    return fetch_industry_news(industry, num_articles)


@mcp.tool()
def get_stock_data_tool(symbols: List[str]) -> str:
    """
    Retrieve real-time stock price, daily change, P/E ratio, market cap and analyst
    recommendations for one or more ticker symbols.

    Args:
        symbols: List of stock ticker symbols (e.g. ['NVDA', 'TSLA', '0700.HK']).

    Returns:
        JSON string with price, change%, market cap, P/E, 52-week range and analyst target.
    """
    return get_stock_data(symbols)


if __name__ == "__main__":
    mcp.run()
