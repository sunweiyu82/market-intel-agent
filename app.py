"""
app.py — Gradio UI for MarketIntel Agent.

Run:
    python app.py
Then open http://127.0.0.1:7860 in your browser.
"""
import os

import gradio as gr
from dotenv import load_dotenv

load_dotenv()

# Lazily initialised so the UI loads even without an API key
_agent = None


def _get_agent(api_key: str):
    """Return (or create) a MarketIntelAgent, injecting the key from the UI."""
    global _agent
    if api_key.strip():
        os.environ["GROQ_API_KEY"] = api_key.strip()
    if _agent is None:
        from agent import MarketIntelAgent
        _agent = MarketIntelAgent()
    return _agent


def analyze(industry: str, symbols_raw: str, api_key: str):
    """Main Gradio handler — calls the agent and returns (report, log, memory)."""
    if not industry.strip():
        return "⚠️ Please enter an industry or topic.", "", ""

    try:
        agent = _get_agent(api_key)
    except ValueError as e:
        return f"❌ {e}", "", ""

    # Build natural-language query
    parts = [f"Please analyse the **{industry.strip()}** industry and identify investment opportunities."]
    if symbols_raw.strip():
        syms = [s.strip().upper() for s in symbols_raw.split(",") if s.strip()]
        parts.append(f"Focus your stock analysis on: {', '.join(syms)}.")
    else:
        parts.append("Identify and include the 4–5 most important stocks in this sector.")

    query = " ".join(parts)

    report, log = agent.run(query)
    memory_info = agent.get_memory_summary()
    log_text = "\n".join(log) if log else "No tool activity recorded."

    return report, log_text, memory_info


def clear_memory_handler(api_key: str):
    global _agent
    try:
        agent = _get_agent(api_key)
        agent.clear_memory()
        return "✅ Memory cleared."
    except Exception as e:
        return f"❌ {e}"


# ── UI Layout ────────────────────────────────────────────────────────────────

HEADER = """
# 📈 MarketIntel — AI Investment Research Agent
**Autonomous agent** that fetches live news + stock data, then synthesises an investment report.
Powered by **Groq LLaMA 3.3** (free) · Live data via RSS & yfinance · Built with MCP tools
"""

EXAMPLES = [
    ["Artificial Intelligence", "NVDA, MSFT, GOOGL, META"],
    ["Semiconductor", "NVDA, AMD, INTC, TSM, ASML"],
    ["Electric Vehicle", "TSLA, BYD, NIO, RIVN, GM"],
    ["Chinese Technology", "BABA, TCEHY, JD, PDD, BIDU"],
    ["Biotech & Pharma", "LLY, NVO, ABBV, PFE, MRNA"],
    ["Energy Transition", "NEE, ENPH, FSLR, BP, XOM"],
]

with gr.Blocks(
    title="MarketIntel Agent",
    theme=gr.themes.Soft(primary_hue="teal", neutral_hue="slate"),
    css=".output-report { font-size: 15px; }",
) as demo:

    gr.Markdown(HEADER)

    with gr.Row():
        # ── Left panel: inputs ───────────────────────────────────────────────
        with gr.Column(scale=1, min_width=320):
            api_key_box = gr.Textbox(
                label="🔑 Groq API Key",
                type="password",
                placeholder="gsk_… (free at console.groq.com)",
                value=os.environ.get("GROQ_API_KEY", ""),
            )
            industry_box = gr.Textbox(
                label="🏭 Industry / Topic",
                placeholder="e.g. Semiconductor, Electric Vehicle, AI …",
                value="Artificial Intelligence",
            )
            symbols_box = gr.Textbox(
                label="📊 Stock Symbols  (optional, comma-separated)",
                placeholder="e.g. NVDA, AMD, TSLA",
            )

            gr.Examples(
                examples=EXAMPLES,
                inputs=[industry_box, symbols_box],
                label="Quick Examples",
            )

            with gr.Row():
                analyze_btn = gr.Button("🔍 Analyse Market", variant="primary")
                clear_btn = gr.Button("🗑 Clear Memory", variant="secondary")

            memory_box = gr.Textbox(
                label="🧠 Short-Term Memory",
                lines=4,
                interactive=False,
                placeholder="Memory contents will appear here after the first query.",
            )

        # ── Right panel: outputs ─────────────────────────────────────────────
        with gr.Column(scale=2):
            report_box = gr.Markdown(
                label="📋 Investment Report",
                value="*Run an analysis to see the report here.*",
                elem_classes=["output-report"],
            )
            log_box = gr.Textbox(
                label="🔧 Agent Activity Log",
                lines=6,
                interactive=False,
                placeholder="Tool calls will be logged here.",
            )

    gr.Markdown(
        "---\n"
        "⚠️ **Disclaimer**: For educational purposes only. "
        "Not financial advice. Always consult a qualified financial adviser."
    )

    # ── Event bindings ───────────────────────────────────────────────────────
    analyze_btn.click(
        fn=analyze,
        inputs=[industry_box, symbols_box, api_key_box],
        outputs=[report_box, log_box, memory_box],
    )
    clear_btn.click(
        fn=clear_memory_handler,
        inputs=[api_key_box],
        outputs=[memory_box],
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)
