# A Share Stock Screener

Codex skill for screening A-share industry and theme candidates, especially AI supply-chain themes such as computing power, optical modules, PCB, CPO, InP/phosphide indium, chips, servers, IDC power, liquid cooling, and related peers.

The skill produces evidence-backed research shortlists. It is not investment advice and should not be used as an automatic buy/sell system.

## What It Does

- Builds an A-share candidate universe from a theme, stock list, or screenshot.
- Resolves stock names and codes, then groups candidates by comparable sub-sector.
- Checks current quote data, recent financial reports, valuation, momentum, liquidity, and risk flags.
- Prioritizes companies with real theme exposure, revenue/profit growth, healthier cash flow, reasonable valuation, and less crowded price action.
- Outputs 1-2 research candidates with catalysts, risks, trigger conditions, and invalidation conditions.

## Install

Copy the skill folder into Codex's user skills directory:

```bash
cp -R a-share-stock-screener ~/.codex/skills/
```

Then restart Codex so it can discover the skill.

If `CODEX_HOME` is set, install to:

```bash
cp -R a-share-stock-screener "$CODEX_HOME/skills/"
```

## Example Prompts

```text
Use $a-share-stock-screener 帮我筛选A股AI算力产业链，重点看未来2-3个季度，排除已经过度炒作、估值过高、财报质量差的标的。
```

```text
$a-share-stock-screener 帮我从磷化铟相关A股里找1-2个最近一到三个季度更值得跟踪的股票。
```

```text
$a-share-stock-screener 这张图片里的AI产业链股票，帮我按财报、估值、动量、风险筛选。
```

## Local Scoring Script

After collecting candidate data into a CSV, run:

```bash
python3 scripts/score_candidates.py --input candidates.csv --mode balanced --top 10 --format markdown
```

Available modes:

- `balanced`: default, balances growth, quality, valuation, and momentum.
- `conservative`: emphasizes financial quality and valuation.
- `aggressive`: emphasizes growth acceleration and momentum.

CSV field definitions are documented in:

- `references/data-schema.md`
- `references/methodology.md`

## Repository Layout

```text
a-share-stock-screener/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── data-schema.md
│   └── methodology.md
└── scripts/
    └── score_candidates.py
```

## Important Limits

- Screenshots and social-media concept tables are treated only as seed lists.
- The skill requires current market and financial data before ranking.
- Missing or stale data must lower confidence.
- ST, *ST, delisting risk, major audit issues, and unsupported concept exposure should be blocked or heavily penalized.
- Final outputs are research candidates, not personalized investment recommendations.
