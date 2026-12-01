"""Monitor del test fuori campione: quando promuovere, quando fermare, quando aspettare.

Dopo aver SIGILLATO una strategia, ogni giorno nuovo si aggiunge il P&L giornaliero e si
guarda dove sta il P&L cumulato rispetto a due rette decise PRIMA (test sequenziale di Wald,
SPRT, tra "nessun vantaggio" e "vantaggio pari a una frazione di quello visto in sviluppo"):

  - sopra la retta alta  -> evidenza sufficiente di vantaggio: si puo' passare al live piccolo;
  - sotto la retta bassa -> evidenza sufficiente di NESSUN vantaggio: si ferma tutto;
  - in mezzo            -> si continua ad aspettare, senza toccare nulla.

Con media giornaliera attesa mu1 e deviazione standard sigma, il log-rapporto di verosimiglianza
dopo n giorni vale (mu1/sigma^2) * (S_n - n*mu1/2), dove S_n e' il P&L cumulato. Le soglie
di Wald diventano quindi due rette parallele nel piano (giorni, P&L cumulato).

    # parametri dal P&L giornaliero di sviluppo (CSV con colonne data, pnl)
    python -m validation.oos_monitor --dev dev_daily.csv --oos oos_daily.csv --out monitor.png
    # oppure a mano
    python -m validation.oos_monitor --mu 6.4 --sigma 41.5 --shrink 0.5
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SPRT:
    mu1: float          # vantaggio giornaliero ipotizzato sotto H1 (gia' "ridotto")
    sigma: float        # deviazione standard giornaliera
    alpha: float = 0.05  # prob. di promuovere una strategia senza vantaggio
    beta: float = 0.20   # prob. di fermare una strategia che il vantaggio ce l'ha

    @property
    def slope(self) -> float:
        return self.mu1 / 2.0

    @property
    def upper_intercept(self) -> float:
        return self.sigma ** 2 / self.mu1 * math.log((1 - self.beta) / self.alpha)

    @property
    def lower_intercept(self) -> float:
        return self.sigma ** 2 / self.mu1 * math.log(self.beta / (1 - self.alpha))

    def upper(self, n):
        return self.upper_intercept + self.slope * np.asarray(n, dtype=float)

    def lower(self, n):
        return self.lower_intercept + self.slope * np.asarray(n, dtype=float)

    def expected_days(self, true_mu: float) -> float:
        """Durata media approssimata del test (formula di Wald) se il vantaggio vero e' true_mu."""
        a = math.log((1 - self.beta) / self.alpha)
        b = math.log(self.beta / (1 - self.alpha))
        drift = (self.mu1 / self.sigma ** 2) * (true_mu - self.mu1 / 2.0)
        if abs(drift) < 1e-12:
            return -a * b / (self.mu1 ** 2 / self.sigma ** 2)
        p_upper = _prob_upper(a, b, drift, self.mu1 / self.sigma)
        return (p_upper * a + (1 - p_upper) * b) / drift

    def decide(self, cum_pnl: float, n_days: int) -> str:
        if cum_pnl >= float(self.upper(n_days)):
            return "PROMUOVI"
        if cum_pnl <= float(self.lower(n_days)):
            return "FERMA"
        return "ASPETTA"


def _prob_upper(a: float, b: float, drift: float, step_scale: float) -> float:
    # approssimazione di Wald: P(uscita in alto) per random walk gaussiano del log-LR
    var = step_scale ** 2
    h = -2.0 * drift / var
    if abs(h) < 1e-12:
        return -b / (a - b)
    return (1 - math.exp(h * b)) / (math.exp(h * a) - math.exp(h * b))


def simulate_sprt(test: SPRT, true_mu: float, n_sims: int = 4000, max_days: int = 3000,
                  seed: int = 0) -> tuple[float, float]:
    """(P(promuovi), durata mediana) simulando giorni gaussiani con media true_mu."""
    rng = np.random.default_rng(seed)
    x = rng.normal(true_mu, test.sigma, size=(n_sims, max_days))
    s = np.cumsum(x, axis=1)
    n = np.arange(1, max_days + 1)
    up = s >= test.upper(n)
    lo = s <= test.lower(n)
    first_up = np.where(up.any(1), up.argmax(1), max_days)
    first_lo = np.where(lo.any(1), lo.argmax(1), max_days)
    promoted = first_up < first_lo
    days = np.minimum(first_up, first_lo) + 1
    return float(promoted.mean()), float(np.median(days))


def load_daily(path: str) -> pd.Series:
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    pnl = next((cols[c] for c in ("pnl", "profit", "profitto", "netto", "net") if c in cols), df.columns[-1])
    tcol = next((cols[c] for c in ("date", "data", "time", "giorno") if c in cols), None)
    s = pd.to_numeric(df[pnl], errors="coerce")
    if tcol is not None:
        s.index = pd.to_datetime(df[tcol], errors="coerce")
    return s.dropna()


def plot(test: SPRT, oos: Optional[pd.Series], out: str, horizon: int, title: str = "") -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = np.arange(0, horizon + 1)
    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=130)
    sd = test.sigma * np.sqrt(np.maximum(n, 1e-9))
    ax.fill_between(n, -1.645 * sd, 1.645 * sd, color="#9aa0a6", alpha=0.18,
                    label="90% dei percorsi SENZA vantaggio")
    full_mu = test.mu1
    ax.fill_between(n, full_mu * n - 1.645 * sd, full_mu * n + 1.645 * sd, color="#4c9be8", alpha=0.15,
                    label="90% dei percorsi CON il vantaggio ipotizzato")
    ax.plot(n, test.upper(n), color="#1a7f37", lw=2, label="PROMUOVI sopra questa retta")
    ax.plot(n, test.lower(n), color="#c62828", lw=2, label="FERMA sotto questa retta")
    if oos is not None and oos.size:
        cum = np.concatenate([[0.0], np.cumsum(oos.to_numpy())])
        ax.plot(np.arange(cum.size), cum, color="#111", lw=2.2, label="P&L fuori campione")
    ax.axhline(0, color="#666", lw=0.8)
    ax.set_xlabel("giorni di trading dopo il sigillo")
    ax.set_ylabel("P&L cumulato")
    ax.set_title(title or "Monitor del test sigillato (SPRT)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def summary(test: SPRT, dev_mu: float) -> str:
    rows = []
    for label, mu in (("nessun vantaggio (0)", 0.0), ("meta' dello sviluppo", dev_mu / 2),
                      ("come in sviluppo", dev_mu)):
        p, med = simulate_sprt(test, mu)
        rows.append(f"| {label} | {mu:.2f} | {100 * p:.0f}% | {med:.0f} |")
    return "\n".join([
        f"- Rette: PROMUOVI se P&L cumulato >= {test.upper_intercept:.1f} + {test.slope:.2f} x giorni; "
        f"FERMA se <= {test.lower_intercept:.1f} + {test.slope:.2f} x giorni",
        f"- Errori scelti: alpha {test.alpha:.0%} (promuovere il nulla), beta {test.beta:.0%} "
        "(scartare un vantaggio vero)",
        "",
        "| Se il vantaggio vero e'... | media/giorno | P(promozione) | giorni mediani alla decisione |",
        "|---|---:|---:|---:|",
        *rows,
    ])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dev", help="CSV del P&L giornaliero di sviluppo (stima mu e sigma)")
    ap.add_argument("--oos", help="CSV del P&L giornaliero fuori campione (dopo il sigillo)")
    ap.add_argument("--mu", type=float, help="media giornaliera di sviluppo (se manca --dev)")
    ap.add_argument("--sigma", type=float, help="deviazione standard giornaliera (se manca --dev)")
    ap.add_argument("--shrink", type=float, default=0.5,
                    help="frazione del vantaggio di sviluppo da ipotizzare (selezione => di solito 0.3-0.5)")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--beta", type=float, default=0.20)
    ap.add_argument("--horizon", type=int, default=500)
    ap.add_argument("--out", default="oos_monitor.png")
    args = ap.parse_args(argv)
    if args.dev:
        dev = load_daily(args.dev)
        mu, sigma = float(dev.mean()), float(dev.std(ddof=1))
    elif args.mu is not None and args.sigma is not None:
        mu, sigma = args.mu, args.sigma
    else:
        raise SystemExit("serve --dev oppure --mu e --sigma")
    test = SPRT(mu1=mu * args.shrink, sigma=sigma, alpha=args.alpha, beta=args.beta)
    oos = load_daily(args.oos) if args.oos else None
    plot(test, oos, args.out, args.horizon)
    print(summary(test, mu))
    if oos is not None and oos.size:
        print(f"\nOggi: {oos.size} giorni, P&L cumulato {oos.sum():.2f} -> **{test.decide(oos.sum(), oos.size)}**")
    print(f"\nGrafico: {Path(args.out).resolve()}")


if __name__ == "__main__":
    main()
