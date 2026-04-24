"""
agent.py — MarketIntel Agent core.

Uses Groq LLM (free tier) with function-calling to orchestrate two MCP tools,
maintains short-term memory across conversation turns, and returns Markdown reports.
"""
import json
import os
from collections import deque

from dotenv import load_dotenv
from groq import Groq

from tools import fetch_industry_news, get_stock_data

load_dotenv()

# ── System Prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are MarketIntel, an elite AI investment research analyst. \
Your mission: help users understand market trends and identify investment opportunities.

WORKFLOW — always follow this order:
1. Call `fetch_industry_news_tool` to get the latest industry headlines.
2. Call `get_stock_data_tool` to retrieve metrics for the most relevant stocks.
3. Synthesise both into a structured Markdown investment report.

REPORT FORMAT:
## 📰 Key News (3–5 bullets citing article titles)
## 📊 Stock Snapshot (table: Symbol | Price | Change | P/E | Analyst Target)
## 💡 Investment Thesis & Opportunities
## ⚠️  Risks & Considerations
## 🔑 Recommendation Summary

Rules:
- Always cite specific article titles when referencing news.
- Be specific with numbers and percentages.
- End with a one-line disclaimer that this is not financial advice.
"""

# ── Tool Schemas (Groq / OpenAI-compatible format) ───────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "fetch_industry_news_tool",
            "description": "Fetch the latest news articles for a given industry or topic.",
            "parameters": {
                "type": "object",
                "properties": {
                    "industry": {
                        "type": "string",
                        "description": "Industry/topic to search (e.g. 'semiconductor', 'EV', 'AI', 'banking').",
                    },
                    "num_articles": {
                        "type": "integer",
                        "description": "Number of articles to fetch (default 10, max 20).",
                        "default": 10,
                    },
                },
                "required": ["industry"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_data_tool",
            "description": (
                "Get real-time stock price, daily change%, P/E ratio, market cap, "
                "52-week range and analyst recommendations for a list of ticker symbols."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Ticker symbols, e.g. ['NVDA', 'TSLA', 'AAPL'].",
                    }
                },
                "required": ["symbols"],
            },
        },
    },
]

# ── Agent Class ──────────────────────────────────────────────────────────────

class MarketIntelAgent:
    """
    Autonomous investment research agent with short-term memory.

    Short-term memory: stores the last `memory_size` conversation turns (user +
    assistant messages) in a deque so the LLM has context across queries.
    """

    MAX_ITERATIONS = 6  # Safety cap on the tool-call loop

    def __init__(self, memory_size: int = 10):
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. "
                "Get a free key at https://console.groq.com and add it to your .env file."
            )
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
        # Short-term memory: stores (user, assistant) pairs — deque auto-evicts oldest
        self.memory: deque = deque(maxlen=memory_size)

    # ── Public API ───────────────────────────────────────────────────────────

    def run(self, user_input: str) -> tuple[str, list[str]]:
        """
        Run the agent for one user turn.

        Returns:
            (markdown_report, activity_log)
        """
        messages = self._build_messages(user_input)
        activity_log: list[str] = []

        for iteration in range(self.MAX_ITERATIONS):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=4096,
                temperature=0.2,
            )

            msg = response.choices[0].message

            # ── No more tool calls → final answer ───────────────────────────
            if not msg.tool_calls:
                final = msg.content or "No response generated."
                self._save_to_memory(user_input, final)
                return final, activity_log

            # ── Append assistant message with tool_calls ─────────────────────
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            })

            # ── Execute each requested tool ──────────────────────────────────
            for tc in msg.tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                activity_log.append(f"🔧 [{iteration+1}] Calling: {name}({args})")
                result = self._dispatch_tool(name, args)
                activity_log.append(f"✅ Result received — {len(result)} chars")

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })

        return "⚠️ Agent reached max iterations without a final answer.", activity_log

    def get_memory_summary(self) -> str:
        """Return a human-readable summary of current short-term memory."""
        if not self.memory:
            return "Memory is empty."
        lines = [f"Memory contains {len(self.memory)} message(s):"]
        for i, m in enumerate(self.memory):
            role = m.get("role", "?").upper()
            preview = (m.get("content") or "")[:80].replace("\n", " ")
            lines.append(f"  [{i+1}] {role}: {preview}…")
        return "\n".join(lines)

    def clear_memory(self):
        """Reset short-term memory."""
        self.memory.clear()

    # ── Private Helpers ──────────────────────────────────────────────────────

    def _build_messages(self, user_input: str) -> list[dict]:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(list(self.memory))
        messages.append({"role": "user", "content": user_input})
        return messages

    def _save_to_memory(self, user_input: str, assistant_response: str):
        self.memory.append({"role": "user", "content": user_input})
        self.memory.append({"role": "assistant", "content": assistant_response})

    def _dispatch_tool(self, name: str, args: dict) -> str:
        if name == "fetch_industry_news_tool":
            return fetch_industry_news(
                industry=args.get("industry", "general"),
                num_articles=args.get("num_articles", 10),
            )
        elif name == "get_stock_data_tool":
            return get_stock_data(symbols=args.get("symbols", []))
        else:
            return json.dumps({"error": f"Unknown tool: {name}"})
