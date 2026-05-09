---
name: a-share-stock-screener
description: "A-share industry/theme stock screening and shortlisting for Chinese equities. Use when the user asks to screen A股/沪深北 stocks by industry chain, concept, theme, or peer group; compare AI产业链, 算力, PCB, 光模块, 芯片, 服务器, 电源, 液冷等方向; find one or two research candidates for the next 1-3 quarters; avoid overhyped expensive names; and evaluate revenue/profit growth, valuation, momentum, financial health, industry barriers, catalysts, and risks. Produces evidence-backed watchlists, not investment advice."
---

# A Share Stock Screener

## Core Rules

Treat every output as a research shortlist, not personalized investment advice. Do not promise that a stock will rise, do not say "must buy", and do not invent probability numbers. Use language like "研究候选", "相对更值得跟踪", "触发条件", and "失效条件".

Always verify the latest available trading date, report period, and data source timestamp before ranking. For "latest", "today", or current-price work, use live/current data access when available; if unavailable, ask for a Wind/iFinD/Choice/东方财富/Tushare/AkShare/券商导出的 table or state the data gap plainly.

Treat screenshots, social media tables, and concept lists as seed universes only. Resolve stock codes, confirm that each company really derives meaningful revenue or orders from the theme, and reject "蹭概念" names when filings or segment data do not support the label.

## Workflow

1. Define scope:
   - Default market: A股沪深北.
   - Default horizon: next 2-3 quarters.
   - Default style: balanced growth at a reasonable price.
   - Exclude ST, *ST, pending delisting, severe audit issues, and companies with clearly stale or unverified data.

2. Build the candidate universe:
   - If the user provides a theme, expand it with current concept/industry constituents from reliable market data sources.
   - If the user provides stocks or an image, extract names, resolve codes, and add directly comparable peers that the user may have missed.
   - Group companies by comparable sub-sector before scoring; do not compare a PCB company directly with an IDC power company without noting the different drivers.

3. Collect minimum data:
   - Price and liquidity: latest close, market cap, 20-day average amount, 20/60/120-day return, relative strength, moving-average position, RSI if available.
   - Growth: latest single-quarter revenue YoY, deducted net profit YoY, prior-quarter growth, margin trend, order/backlog/capacity clues if credible.
   - Quality: ROE, gross margin, net margin, operating cash flow to net profit, debt/assets, current ratio, receivables and inventory growth versus revenue.
   - Valuation: PE TTM, forward PE if reliable, PEG, PS/PB, and industry percentile.
   - Theme and catalysts: revenue exposure, customer certification, policy/order/capacity catalyst, product barrier, supply-chain position, analyst estimate revisions if sourced.

4. Apply hard gates before ranking:
   - Block ST/*ST, delisting warnings, non-standard audit opinions, major accounting fraud or investigation risk.
   - Block or heavily penalize stale data, unverified concept exposure, repeated negative operating cash flow, debt stress, major pledge/unlock/reduction pressure, and extreme valuation after a parabolic move.
   - Require evidence for "营收利润双增"; prefer deducted net profit over headline net profit when one-off gains distort results.

5. Score and rank:
   - Use `scripts/score_candidates.py` when candidate data is available as CSV.
   - Read `references/methodology.md` for the scoring model and risk rules.
   - Read `references/data-schema.md` for the CSV columns expected by the script.
   - Score within comparable sub-sectors whenever enough peers exist; otherwise label the ranking as cross-sector and lower confidence.

6. Produce the answer:
   - Start with the one or two best research candidates and a concise "why these, why not the others" explanation.
   - Include a table with code/name, sub-sector, score, latest data date, latest revenue/profit growth, valuation percentile, momentum, catalysts, and main risks.
   - Add "买入前必须复核" items: next earnings date, latest announcement, abnormal volume/price move, upcoming unlock/reduction, and whether the thesis fails below key business or price conditions.
   - Cite every material data source with dates. If data is incomplete, show the missing fields and do not over-rank the stock.

## Local Scoring

Use the scorer after gathering a CSV:

```bash
python3 scripts/score_candidates.py --input candidates.csv --mode balanced --top 10 --format markdown
```

Modes:

- `balanced`: default; growth and quality matter most while valuation and momentum must be reasonable.
- `conservative`: gives more weight to financial quality and valuation, useful after a theme has already rallied.
- `aggressive`: gives more weight to growth acceleration and momentum, useful for early-stage breakouts but higher false-positive risk.

The script is a ranking aid, not a substitute for source checking. Override the output when current filings, announcements, or trading context contradict the numeric score.
