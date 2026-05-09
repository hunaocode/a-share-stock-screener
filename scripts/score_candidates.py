#!/usr/bin/env python3
"""Rank A-share candidates from a CSV export.

The script is intentionally dependency-free so it can run inside restricted
workspaces. It is a scoring aid; source verification and investment judgment
remain outside the script.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from dataclasses import dataclass, field
from typing import Any, Iterable


MODES = {
    "balanced": {
        "theme": 15,
        "growth": 25,
        "quality": 20,
        "valuation": 15,
        "momentum": 15,
        "catalyst": 10,
    },
    "conservative": {
        "theme": 10,
        "growth": 20,
        "quality": 30,
        "valuation": 20,
        "momentum": 10,
        "catalyst": 10,
    },
    "aggressive": {
        "theme": 15,
        "growth": 30,
        "quality": 15,
        "valuation": 10,
        "momentum": 20,
        "catalyst": 10,
    },
}

TRUTHY = {"1", "true", "yes", "y", "是", "有", "st", "*st"}
HARD_RISK_WORDS = ("退市", "非标", "造假", "立案", "重大违法", "暂停上市")
SOFT_RISK_WORDS = ("解禁", "减持", "质押", "诉讼", "商誉", "客户集中", "现金流")


@dataclass
class ScoreResult:
    row: dict[str, str]
    total: float
    components: dict[str, float]
    penalty: float
    status: str
    flags: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def parse_number(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text in {"-", "--", "NA", "N/A", "nan", "None"}:
        return None
    multiplier = 1.0
    if text.endswith("%"):
        text = text[:-1]
    if text.endswith("亿"):
        multiplier = 100_000_000.0
        text = text[:-1]
    elif text.endswith("万"):
        multiplier = 10_000.0
        text = text[:-1]
    text = text.replace(",", "").replace("，", "")
    try:
        value_float = float(text)
    except ValueError:
        return None
    if math.isnan(value_float) or math.isinf(value_float):
        return None
    return value_float * multiplier


def truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in TRUTHY


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def linear(value: float | None, low: float, high: float, *, inverse: bool = False) -> float | None:
    if value is None:
        return None
    if high == low:
        return None
    score = (value - low) / (high - low) * 100.0
    if inverse:
        score = 100.0 - score
    return clamp(score)


def band_score(value: float | None, ideal_low: float, ideal_high: float, hard_low: float, hard_high: float) -> float | None:
    if value is None:
        return None
    if ideal_low <= value <= ideal_high:
        return 100.0
    if value < ideal_low:
        return clamp((value - hard_low) / (ideal_low - hard_low) * 100.0)
    return clamp((hard_high - value) / (hard_high - ideal_high) * 100.0)


def score_bool(value: Any) -> float | None:
    text = str(value or "").strip()
    if not text:
        return None
    return 100.0 if truthy(text) else 0.0


def weighted_average(items: Iterable[tuple[float | None, float, str]], missing: list[str]) -> float:
    total = 0.0
    weight = 0.0
    for score, item_weight, name in items:
        if score is None:
            missing.append(name)
            continue
        total += score * item_weight
        weight += item_weight
    if weight == 0:
        return 50.0
    return total / weight


def field(row: dict[str, str], name: str) -> str:
    return row.get(name, "").strip()


def num(row: dict[str, str], name: str) -> float | None:
    return parse_number(row.get(name))


def score_theme(row: dict[str, str], missing: list[str]) -> float:
    return weighted_average(
        (
            (linear(num(row, "theme_relevance"), 0, 100), 0.6, "theme_relevance"),
            (linear(num(row, "barrier_score"), 0, 100), 0.4, "barrier_score"),
        ),
        missing,
    )


def score_growth(row: dict[str, str], missing: list[str]) -> float:
    profit = num(row, "deducted_profit_yoy_latest")
    if profit is None:
        profit = num(row, "profit_yoy_latest")
    profit_prev = num(row, "deducted_profit_yoy_prev")
    revenue = num(row, "revenue_yoy_latest")
    revenue_prev = num(row, "revenue_yoy_prev")

    revenue_accel = revenue - revenue_prev if revenue is not None and revenue_prev is not None else None
    profit_accel = profit - profit_prev if profit is not None and profit_prev is not None else None

    return weighted_average(
        (
            (linear(revenue, 0, 60), 0.30, "revenue_yoy_latest"),
            (linear(profit, 0, 90), 0.35, "deducted_profit_yoy_latest/profit_yoy_latest"),
            (linear(revenue_accel, -20, 30), 0.15, "revenue_acceleration"),
            (linear(profit_accel, -30, 60), 0.10, "profit_acceleration"),
            (linear(num(row, "gross_margin_delta"), -5, 8), 0.10, "gross_margin_delta"),
        ),
        missing,
    )


def score_quality(row: dict[str, str], missing: list[str]) -> float:
    revenue = num(row, "revenue_yoy_latest")
    receivables = num(row, "receivables_yoy")
    inventory = num(row, "inventory_yoy")

    receivable_quality = None
    if revenue is not None and receivables is not None:
        receivable_quality = linear(receivables - revenue, 50, -20)
    inventory_quality = None
    if revenue is not None and inventory is not None:
        inventory_quality = linear(inventory - revenue, 50, -20)

    return weighted_average(
        (
            (linear(num(row, "roe_ttm"), 0, 22), 0.20, "roe_ttm"),
            (linear(num(row, "gross_margin"), 10, 55), 0.12, "gross_margin"),
            (linear(num(row, "net_margin"), 0, 25), 0.12, "net_margin"),
            (linear(num(row, "ocf_to_net_profit_ttm"), -0.5, 1.2), 0.22, "ocf_to_net_profit_ttm"),
            (linear(num(row, "debt_to_asset"), 85, 25), 0.16, "debt_to_asset"),
            (linear(num(row, "current_ratio"), 0.7, 2.0), 0.08, "current_ratio"),
            (receivable_quality, 0.05, "receivables_vs_revenue"),
            (inventory_quality, 0.05, "inventory_vs_revenue"),
        ),
        missing,
    )


def score_valuation(row: dict[str, str], missing: list[str]) -> float:
    pe_percentile = band_score(num(row, "pe_percentile_industry"), 20, 65, 0, 95)
    ps_percentile = band_score(num(row, "ps_percentile_industry"), 15, 65, 0, 95)
    pb_percentile = band_score(num(row, "pb_percentile_industry"), 15, 70, 0, 98)
    peg = linear(num(row, "peg"), 3.0, 0.6)
    pe = band_score(num(row, "pe_ttm"), 10, 45, 0, 120)

    return weighted_average(
        (
            (pe_percentile, 0.35, "pe_percentile_industry"),
            (ps_percentile, 0.20, "ps_percentile_industry"),
            (pb_percentile, 0.10, "pb_percentile_industry"),
            (peg, 0.25, "peg"),
            (pe, 0.10, "pe_ttm"),
        ),
        missing,
    )


def score_momentum(row: dict[str, str], missing: list[str]) -> float:
    return weighted_average(
        (
            (band_score(num(row, "return_20d"), 0, 22, -20, 65), 0.20, "return_20d"),
            (band_score(num(row, "return_60d"), 5, 55, -30, 140), 0.25, "return_60d"),
            (band_score(num(row, "return_120d"), 5, 90, -40, 220), 0.15, "return_120d"),
            (linear(num(row, "rel_strength_60d"), 40, 95), 0.15, "rel_strength_60d"),
            (score_bool(row.get("above_sma20")), 0.08, "above_sma20"),
            (score_bool(row.get("above_sma60")), 0.08, "above_sma60"),
            (band_score(num(row, "volume_ratio_20d"), 0.8, 2.5, 0.2, 6.0), 0.05, "volume_ratio_20d"),
            (band_score(num(row, "rsi14"), 45, 75, 20, 92), 0.04, "rsi14"),
        ),
        missing,
    )


def score_catalyst(row: dict[str, str], missing: list[str]) -> float:
    return weighted_average(
        (
            (linear(num(row, "catalyst_score"), 0, 100), 0.65, "catalyst_score"),
            (linear(num(row, "institutional_score"), 0, 100), 0.35, "institutional_score"),
        ),
        missing,
    )


def risk_penalty(row: dict[str, str], flags: list[str]) -> tuple[float, bool]:
    penalty = 0.0
    blocked = False

    if truthy(row.get("is_st")):
        flags.append("ST/*ST")
        blocked = True
    if truthy(row.get("audit_issue")):
        flags.append("audit_issue")
        blocked = True
    if truthy(row.get("regulatory_risk")):
        flags.append("regulatory_risk")
        penalty -= 20

    risk_text = field(row, "risk_flags")
    for word in HARD_RISK_WORDS:
        if word in risk_text:
            flags.append(word)
            blocked = True
    for word in SOFT_RISK_WORDS:
        if word in risk_text:
            flags.append(word)
            penalty -= 5

    revenue = num(row, "revenue_yoy_latest")
    profit = num(row, "deducted_profit_yoy_latest")
    if profit is None:
        profit = num(row, "profit_yoy_latest")
    if revenue is not None and revenue < 0:
        flags.append("revenue_negative")
        penalty -= 12
    if profit is not None and profit < 0:
        flags.append("profit_negative")
        penalty -= 16

    ocf = num(row, "ocf_to_net_profit_ttm")
    if ocf is not None and ocf < 0:
        flags.append("negative_ocf_to_profit")
        penalty -= 12

    debt = num(row, "debt_to_asset")
    if debt is not None and debt > 85:
        flags.append("debt_stress")
        blocked = True
    elif debt is not None and debt > 70:
        flags.append("high_debt")
        penalty -= 10

    pe_pct = num(row, "pe_percentile_industry")
    r60 = num(row, "return_60d")
    r20 = num(row, "return_20d")
    rsi = num(row, "rsi14")
    if pe_pct is not None and pe_pct > 90:
        flags.append("valuation_top_decile")
        penalty -= 14
    if r60 is not None and r60 > 120:
        flags.append("parabolic_60d")
        penalty -= 16
    if r20 is not None and r20 > 60:
        flags.append("parabolic_20d")
        penalty -= 12
    if rsi is not None and rsi > 85:
        flags.append("rsi_overheated")
        penalty -= 8

    pledge = num(row, "pledge_ratio")
    if pledge is not None and pledge > 35:
        flags.append("high_pledge")
        penalty -= 8
    unlock = num(row, "unlock_pressure")
    if unlock is not None and unlock > 70:
        flags.append("unlock_pressure")
        penalty -= 8

    stale = num(row, "data_fresh_days")
    if stale is not None and stale > 45:
        flags.append("stale_data")
        penalty -= 12

    return penalty, blocked


def score_row(row: dict[str, str], mode: str) -> ScoreResult:
    missing: list[str] = []
    flags: list[str] = []
    components = {
        "theme": score_theme(row, missing),
        "growth": score_growth(row, missing),
        "quality": score_quality(row, missing),
        "valuation": score_valuation(row, missing),
        "momentum": score_momentum(row, missing),
        "catalyst": score_catalyst(row, missing),
    }
    weights = MODES[mode]
    total = sum(components[key] * weights[key] / 100.0 for key in weights)

    penalty, blocked = risk_penalty(row, flags)
    missing_penalty = min(12.0, len(set(missing)) * 0.35)
    if missing_penalty:
        penalty -= missing_penalty
        flags.append(f"missing_fields:{len(set(missing))}")

    total = clamp(total + penalty)
    status = "BLOCK" if blocked else "WARN" if penalty <= -18 else "PASS"
    return ScoreResult(row=row, total=total, components=components, penalty=penalty, status=status, flags=flags, missing=sorted(set(missing)))


def read_csv(path: str) -> list[dict[str, str]]:
    if path == "-":
        text = sys.stdin.read()
        handle = io.StringIO(text)
        return list(csv.DictReader(handle))
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def format_markdown(results: list[ScoreResult], top: int, include_failed: bool) -> str:
    rows = results if include_failed else [item for item in results if item.status != "BLOCK"]
    rows = rows[:top]
    headers = [
        "Rank",
        "Status",
        "Code",
        "Name",
        "Category",
        "Total",
        "Theme",
        "Growth",
        "Quality",
        "Value",
        "Momentum",
        "Catalyst",
        "Penalty",
        "Flags",
    ]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for index, result in enumerate(rows, start=1):
        row = result.row
        values = [
            str(index),
            result.status,
            field(row, "code"),
            field(row, "name"),
            field(row, "category"),
            f"{result.total:.1f}",
            f"{result.components['theme']:.1f}",
            f"{result.components['growth']:.1f}",
            f"{result.components['quality']:.1f}",
            f"{result.components['valuation']:.1f}",
            f"{result.components['momentum']:.1f}",
            f"{result.components['catalyst']:.1f}",
            f"{result.penalty:.1f}",
            ", ".join(result.flags[:5]),
        ]
        lines.append("| " + " | ".join(value.replace("|", "/") for value in values) + " |")

    if not rows:
        lines.append("\nNo non-blocked candidates matched the filters.")
    return "\n".join(lines)


def format_json(results: list[ScoreResult], top: int, include_failed: bool) -> str:
    rows = results if include_failed else [item for item in results if item.status != "BLOCK"]
    rows = rows[:top]
    payload = []
    for result in rows:
        payload.append(
            {
                "code": field(result.row, "code"),
                "name": field(result.row, "name"),
                "category": field(result.row, "category"),
                "total": round(result.total, 2),
                "components": {key: round(value, 2) for key, value in result.components.items()},
                "penalty": round(result.penalty, 2),
                "status": result.status,
                "flags": result.flags,
                "missing": result.missing,
            }
        )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def format_csv(results: list[ScoreResult], top: int, include_failed: bool) -> str:
    rows = results if include_failed else [item for item in results if item.status != "BLOCK"]
    rows = rows[:top]
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "rank",
            "status",
            "code",
            "name",
            "category",
            "total",
            "theme",
            "growth",
            "quality",
            "valuation",
            "momentum",
            "catalyst",
            "penalty",
            "flags",
            "missing",
        ]
    )
    for index, result in enumerate(rows, start=1):
        writer.writerow(
            [
                index,
                result.status,
                field(result.row, "code"),
                field(result.row, "name"),
                field(result.row, "category"),
                f"{result.total:.2f}",
                f"{result.components['theme']:.2f}",
                f"{result.components['growth']:.2f}",
                f"{result.components['quality']:.2f}",
                f"{result.components['valuation']:.2f}",
                f"{result.components['momentum']:.2f}",
                f"{result.components['catalyst']:.2f}",
                f"{result.penalty:.2f}",
                ";".join(result.flags),
                ";".join(result.missing),
            ]
        )
    return output.getvalue()


def self_test() -> int:
    sample = """code,name,category,theme_relevance,barrier_score,catalyst_score,institutional_score,revenue_yoy_latest,revenue_yoy_prev,deducted_profit_yoy_latest,deducted_profit_yoy_prev,gross_margin_delta,roe_ttm,gross_margin,net_margin,ocf_to_net_profit_ttm,debt_to_asset,current_ratio,receivables_yoy,inventory_yoy,pe_percentile_industry,peg,return_20d,return_60d,return_120d,rel_strength_60d,above_sma20,above_sma60,volume_ratio_20d,rsi14,risk_flags
000001.SZ,Alpha,PCB,90,82,75,62,38,22,55,28,2,14,32,11,0.9,44,1.4,25,18,45,1.1,9,28,42,78,true,true,1.6,64,
000002.SZ,Beta,PCB,88,75,80,70,18,25,20,35,-1,9,24,6,0.2,62,1.0,45,52,92,2.8,35,130,180,94,true,true,4.8,88,解禁
000003.SZ,Gamma,PCB,65,60,40,35,-5,4,-12,8,-4,5,18,2,-0.2,72,0.8,25,30,35,1.6,-8,-12,10,42,false,false,0.6,38,
"""
    reader = csv.DictReader(io.StringIO(sample))
    results = sorted((score_row(row, "balanced") for row in reader), key=lambda item: item.total, reverse=True)
    if results[0].row["name"] != "Alpha":
        print("self-test failed: expected Alpha to rank first", file=sys.stderr)
        return 1
    print(format_markdown(results, top=3, include_failed=True))
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rank A-share stock candidates from a CSV export.")
    parser.add_argument("--input", "-i", help="CSV input path, or '-' for stdin.")
    parser.add_argument("--mode", choices=sorted(MODES), default="balanced", help="Scoring mode.")
    parser.add_argument("--top", type=int, default=10, help="Number of rows to print.")
    parser.add_argument("--format", choices=("markdown", "json", "csv"), default="markdown", help="Output format.")
    parser.add_argument("--include-failed", action="store_true", help="Include BLOCK candidates in output.")
    parser.add_argument("--self-test", action="store_true", help="Run an in-memory smoke test.")
    args = parser.parse_args(argv)
    if not args.self_test and not args.input:
        parser.error("--input is required unless --self-test is used")
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.self_test:
        return self_test()

    rows = read_csv(args.input)
    results = sorted((score_row(row, args.mode) for row in rows), key=lambda item: item.total, reverse=True)
    if args.format == "json":
        print(format_json(results, args.top, args.include_failed))
    elif args.format == "csv":
        print(format_csv(results, args.top, args.include_failed), end="")
    else:
        print(format_markdown(results, args.top, args.include_failed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
