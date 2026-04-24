# 📈 MarketIntel — AI Investment Research Agent

> Autonomous AI Agent that fetches **live industry news** and **real-time stock data**, then synthesises a structured investment report — all powered by free tools.

---

## 🏗 Architecture

```
User (Gradio UI)
       │
       ▼
  agent.py  ──── Short-term Memory (deque, last 10 messages)
       │
       │  LLM reasoning loop (Groq LLaMA 3.3-70b, FREE)
       │
   ┌───┴───────────────────────┐
   │                           │
   ▼                           ▼
Tool 1: fetch_industry_news   Tool 2: get_stock_data
(Google News RSS + Reuters)   (yfinance — real-time prices)
       │                           │
       └──── mcp_server.py ────────┘
             (MCP-compliant, testable with MCP Inspector)
```

| File | Role |
|---|---|
| `tools.py` | Raw tool logic (no dependencies on MCP or LLM) |
| `mcp_server.py` | MCP-compliant server wrapping both tools |
| `agent.py` | Agent loop: LLM reasoning + tool dispatch + memory |
| `app.py` | Gradio web UI |

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ (only for MCP Inspector testing)
- A **free** [Groq API key](https://console.groq.com) (no credit card needed)

### 2. Install dependencies
```bash
cd market-intel-agent
pip install -r requirements.txt
```

### 3. Set your API key
```bash
# Windows
copy .env.example .env
# Then open .env and replace "your_groq_api_key_here" with your actual key
```

### 4. Run the agent
```bash
python app.py
```
Open **http://localhost:7860** in your browser.

---

## 🔧 Testing MCP Tools with MCP Inspector

The MCP Inspector lets you call each tool interactively — this is how you demonstrate MCP compliance.

```bash
# Install MCP Inspector (one-time)
npm install -g @modelcontextprotocol/inspector

# Launch Inspector connected to our MCP server
npx @modelcontextprotocol/inspector python mcp_server.py
```

Then open http://localhost:5173 in your browser.  
You will see both tools listed — call them with custom inputs to verify they work.

---

## 🧠 How Short-Term Memory Works

`MarketIntelAgent` maintains a `collections.deque(maxlen=10)` that stores the last 5 conversation exchanges (10 messages: 5 user + 5 assistant).

Every new query prepends the entire memory to the message list sent to the LLM, giving the model conversational context across multiple turns.  The UI shows the current memory state in real-time.

---

## 📋 Sample Report Structure

```markdown
## 📰 Key News
- NVDA surges 8% after beating Q3 earnings expectations …

## 📊 Stock Snapshot
| Symbol | Price   | Change | P/E  | Target |
|--------|---------|--------|------|--------|
| NVDA   | $875.23 | +2.3%  | 42.1 | $1,050 |

## 💡 Investment Thesis & Opportunities
…

## ⚠️ Risks & Considerations
…

## 🔑 Recommendation Summary
…
```

---

## ⚠️ Network Note (Mainland China Users)
Google News RSS may be blocked. The tool automatically falls back to Reuters RSS.  
For best results, run with a VPN enabled.

---

## ⚠️ Disclaimer
This tool is for **educational purposes only**.  
Nothing here constitutes financial advice. Always consult a qualified financial adviser before investing.

---

## 📦 GitHub Setup
```bash
git init
git add .
git commit -m "Initial commit: MarketIntel Agent"
git remote add origin https://github.com/YOUR_USERNAME/market-intel-agent.git
git push -u origin main
```
