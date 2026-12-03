"""Genera mt5/TrendPortfolio_FTMO.mq5 dall'EA principale cambiando solo i valori predefiniti.

    python mt5/tools/make_ftmo_variant.py

Cosi' le due versioni restano sempre identiche nella logica.
"""
from __future__ import annotations

import re
from pathlib import Path

MT5 = Path(__file__).resolve().parents[1]
SRC = MT5 / "TrendPortfolio_PropGuard.mq5"
DST = MT5 / "TrendPortfolio_FTMO.mq5"

DEFAULTS = {
    "InpSymbols": ('"XAUUSD,XAGUSD,USOIL.cash,UKOIL.cash,US500.cash,US100.cash,US30.cash,GER40.cash,UK100.cash,'
                   'JP225.cash,EURUSD,GBPUSD,USDJPY,AUDUSD,USDCAD,USDCHF,NZDUSD"',
                   "Simboli FTMO (quelli non trovati vengono saltati e scritti nel diario)"),
    "InpProfitTargetPct": ("10.0", "Target fase 1 FTMO: 10% (fase 2: 5, conto finanziato: 0)"),
    "InpDayResetHour": ("1", "Azzeramento giornaliero FTMO = mezzanotte italiana. Metti 0 se l'ora del server "
                             "e' uguale a quella italiana"),
}


def make() -> str:
    s = SRC.read_text(encoding="utf-8")
    for name, (value, comment) in DEFAULTS.items():
        s, k = re.subn(rf"(input\s+\w+\s+{name}\s*=\s*)[^;]+;[^\n]*", lambda m: f"{m.group(1)}{value}; // {comment}", s)
        assert k == 1, name
    s = s.replace("//|                                    TrendPortfolio_PropGuard.mq5  |",
                  "//|              TrendPortfolio_FTMO.mq5 (versione preconfigurata)   |")
    s = s.replace("//| COSA FA                                                          |",
                  "//| VERSIONE PRECONFIGURATA PER FTMO (prova gratuita / fase 1)       |\n"
                  "//| Basta trascinarla sul grafico XAUUSD e premere OK.               |\n"
                  "//| Generata da mt5/tools/make_ftmo_variant.py: non modificarla a    |\n"
                  "//| mano, modifica TrendPortfolio_PropGuard.mq5 e rigenerala.        |\n"
                  "//|                                                                  |\n"
                  "//| COSA FA                                                          |", 1)
    DST.write_text(s, encoding="utf-8")
    return str(DST)


if __name__ == "__main__":
    print("scritto", make())
