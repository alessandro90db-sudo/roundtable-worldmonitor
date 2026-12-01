"""Genera tabelle e grafici sugli scenari di challenge prop.

    python -m propsim.run_scenarios            # ~1-2 minuti, scrive in results/
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .engine import prob_at_least_one, simulate_firm, simulate_phase
from .rules import PRESETS, CFD_2STEP_100K, Strategy, with_expectancy, zero_edge

RESULTS = Path(__file__).resolve().parents[1] / "results"
N = 20_000


def styles() -> list[Strategy]:
    return [
        zero_edge("A. Moneta prudente: 0,5% x 2 trade/g, costi 0,05R", risk_per_trade=0.005,
                  trades_per_day=2, cost_r=0.05),
        zero_edge("B. Moneta aggressiva: 2% x 1 trade/g, costi 0,02R", risk_per_trade=0.02,
                  trades_per_day=1, cost_r=0.02),
        zero_edge("C. All-in stile 'Outlier': tutto lo spazio, RR 3, costi 0,01R", reward_risk=3.0,
                  use_full_room=True, cost_r=0.01, funded_stop_at=0.05),
        zero_edge("D. Scalper: 0,5% x 5 trade/g, stop stretti (costi 0,15R)", risk_per_trade=0.005,
                  trades_per_day=5, cost_r=0.15),
        with_expectancy("E. Retail tipico: aspettativa -0,10R, 1% x 3 trade/g", -0.10,
                        risk_per_trade=0.01, trades_per_day=3),
        with_expectancy("F. Edge reale piccolo: +0,05R, 0,5% x 3 trade/g", 0.05,
                        risk_per_trade=0.005, trades_per_day=3),
        with_expectancy("G. Edge reale buono: +0,15R, 0,5% x 3 trade/g", 0.15,
                        risk_per_trade=0.005, trades_per_day=3),
    ]


def fmt_pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def fmt_usd(x: float) -> str:
    return f"{x:,.0f} $".replace(",", ".")


def table_styles_by_firm() -> tuple[str, list[dict]]:
    rows = []
    lines = []
    for key, firm in PRESETS.items():
        lines.append(f"\n### {firm.name}\n\n_{firm.note}_\n")
        lines.append("| Strategia | Aspettativa/trade | P(finanziato) | Giorni mediani | P(>=1 payout) "
                     "| Payout medio se finanziato | Costo medio | **Netto medio per tentativo** | P(netto > 0) |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for s in styles():
            sim = simulate_firm(firm, s, n=N, seed=42)
            sm = sim.summary()
            sm["preset"] = key
            rows.append(sm)
            lines.append(
                f"| {s.name} | {s.expectancy_r:+.2f}R | {fmt_pct(sm['p_finanziato'])} | "
                f"{sm['giorni_mediani_al_finanziato']:.0f} | {fmt_pct(sm['p_almeno_un_payout'])} | "
                f"{fmt_usd(sm['payout_medio_se_finanziato_usd'])} | {fmt_usd(sm['costo_medio_usd'])} | "
                f"**{fmt_usd(sm['netto_medio_per_tentativo_usd'])}** | {fmt_pct(sm['p_netto_positivo'])} |")
    return "\n".join(lines), rows


def pass_vs_edge() -> tuple[str, dict]:
    firm = CFD_2STEP_100K
    edges = np.round(np.arange(-0.20, 0.2001, 0.05), 2)
    sizings = {
        "0,25% x 4 trade/g": dict(risk_per_trade=0.0025, trades_per_day=4),
        "0,5% x 2 trade/g": dict(risk_per_trade=0.005, trades_per_day=2),
        "1% x 1 trade/g": dict(risk_per_trade=0.01, trades_per_day=1),
        "2% x 1 trade/g": dict(risk_per_trade=0.02, trades_per_day=1),
        "All-in (tutto lo spazio)": dict(use_full_room=True),
    }
    curves: dict[str, list[float]] = {}
    for label, kw in sizings.items():
        vals = []
        for e in edges:
            s = with_expectancy(f"{label} {e:+.2f}", float(e), **kw)
            p = 1.0
            rng = np.random.default_rng(100)
            for ph in firm.phases:
                p *= simulate_phase(ph, s, N, rng).passed.mean()
            vals.append(float(p))
        curves[label] = vals

    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=140)
    for label, vals in curves.items():
        ax.plot(edges, np.array(vals) * 100, marker="o", lw=2, label=label)
    ax.axvline(0, color="#888", lw=1, ls="--")
    ax.set_xlabel("Aspettativa netta per trade (multipli di R)")
    ax.set_ylabel("Probabilita' di superare entrambe le fasi (%)")
    ax.set_title("Challenge 2-step 10%/5%, perdita max 10%, giornaliera 5%\n"
                 "Senza edge conviene la varianza (pochi trade grandi); con edge conviene il contrario")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "propsim_pass_vs_edge.png")
    plt.close(fig)

    lines = ["| Dimensionamento | " + " | ".join(f"{e:+.2f}R" for e in edges) + " |",
             "|---|" + "---:|" * len(edges)]
    for label, vals in curves.items():
        lines.append(f"| {label} | " + " | ".join(fmt_pct(v) for v in vals) + " |")
    return "\n".join(lines), {"edges": edges.tolist(), "curves": curves}


def multi_accounts(rows: list[dict]) -> str:
    sel = [r for r in rows if r["preset"] == "cfd_2step"]
    ks = [1, 3, 5, 10, 20]
    lines = ["| Strategia | " + " | ".join(f"{k} conti" for k in ks) + " |", "|---|" + "---:|" * len(ks)]
    for r in sel:
        p = r["p_almeno_un_payout"]
        lines.append(f"| {r['strategia']} | " + " | ".join(fmt_pct(prob_at_least_one(p, k)) for k in ks) + " |")
    return "\n".join(lines)


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    t1, rows = table_styles_by_firm()
    t2, curves = pass_vs_edge()
    t3 = multi_accounts(rows)
    md = [
        "# Simulazioni challenge prop (Monte Carlo, 20.000 tentativi per riga)",
        "",
        "Valori in USD per tentativo (fee + eventuali abbonamenti/attivazione), payout entro 250 giorni",
        "di trading dal finanziamento. Le regole sono approssimazioni di regolamenti tipici: vedi",
        "`propsim/rules.py`. 'Aspettativa' = guadagno medio per trade in multipli del rischio, al",
        "netto dei costi. Una strategia 'moneta' ha aspettativa lorda zero: nessun vantaggio.",
        "",
        "## 1. Stili di trading a confronto",
        t1,
        "",
        "## 2. Probabilita' di superare la 2-step in funzione dell'edge e del dimensionamento",
        "",
        "![pass vs edge](propsim_pass_vs_edge.png)",
        "",
        t2,
        "",
        "## 3. Perche' 'passano una prop dopo l'altra': probabilita' di almeno un payout su k conti",
        "",
        "(2-step 100k, tentativi indipendenti: nessun hedging tra conti, che e' vietato)",
        "",
        t3,
        "",
    ]
    (RESULTS / "propsim_results.md").write_text("\n".join(md), encoding="utf-8")
    (RESULTS / "propsim_results.json").write_text(json.dumps({"rows": rows, "pass_vs_edge": curves},
                                                             indent=1, default=float), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
