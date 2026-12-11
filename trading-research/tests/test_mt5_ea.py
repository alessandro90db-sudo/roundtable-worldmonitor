"""Test degli EA MT5: sintassi (g++) e logica (simulatore C++ vs versione Python)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EA = ROOT / "mt5" / "TrendPortfolio_PropGuard.mq5"
DATA = ROOT / "data" / "raw" / "spot" / "BTCUSDT" / "1d"
GOLD = [ROOT / "data" / "raw" / "spot" / "PAXGUSDT" / "1m", ROOT / "data" / "raw" / "um" / "XAUUSDT" / "1m"]
H1 = Path(os.environ.get("MT5_H1", ROOT / "data" / "raw" / "mt5_h1"))     # archivio privato delle barre da 1 ora

needs_gpp = pytest.mark.skipif(shutil.which("g++") is None, reason="g++ non disponibile")


@needs_gpp
@pytest.mark.parametrize("name", ["TrendPortfolio_PropGuard.mq5", "TrendPortfolio_FTMO.mq5",
                                  "TargetPiccolo_Ritracciamento.mq5", "EsportaDati.mq5", "PaniereGrande.mq5"])
def test_ea_syntax(name):
    res = subprocess.run([sys.executable, str(ROOT / "mt5" / "tools" / "mql5_syntax_check.py"),
                          str(ROOT / "mt5" / name)], capture_output=True, text=True, cwd=ROOT)
    assert res.returncode == 0, res.stdout + res.stderr


@needs_gpp
@pytest.mark.skipif(not DATA.exists(), reason="dati giornalieri non scaricati (data/binance.py)")
def test_ea_logic_matches_python_and_guard_works():
    res = subprocess.run([sys.executable, str(ROOT / "mt5" / "tools" / "ea_logic_test.py")],
                         capture_output=True, text=True, cwd=ROOT, timeout=900)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "ESITO: OK" in res.stdout


@needs_gpp
@pytest.mark.skipif(not all(p.exists() for p in GOLD), reason="dati a 1 minuto dell'oro non scaricati")
def test_retracement_ea_matches_python_trade_by_trade():
    res = subprocess.run([sys.executable, str(ROOT / "mt5" / "tools" / "ea_ritracciamento_test.py")],
                         capture_output=True, text=True, cwd=ROOT, timeout=1800)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "ESITO: OK" in res.stdout


@needs_gpp
@pytest.mark.skipif(not Path("/usr/include/zlib.h").exists(), reason="zlib.h non disponibile")
def test_export_script_writes_exactly_the_terminal_data():
    res = subprocess.run([sys.executable, str(ROOT / "mt5" / "tools" / "esporta_test.py")],
                         capture_output=True, text=True, cwd=ROOT, timeout=900)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "ESITO: OK" in res.stdout


def test_basket_ea_has_the_35_ideas_of_the_studies():
    """Le 35 idee scritte nell'EA del paniere grande (mercato, regola, uscita, peso) sono quelle della prova."""
    sys.path.insert(0, str(ROOT))
    from mt5.tools.ea_paniere_test import IDEE, idee_dell_ea, stesse_idee
    ea = idee_dell_ea()
    assert len(ea) == 35 and None not in ea
    assert stesse_idee(ea, [tuple(x) for x in IDEE])
    assert abs(sum(x[4] for x in ea) - sum(x[4] for x in IDEE)) < 1e-9


@needs_gpp
@pytest.mark.skipif(not H1.exists(), reason="barre da 1 ora di MT5 non trovate (MT5_H1)")
def test_basket_ea_matches_the_studies_trade_by_trade():
    sys.path.insert(0, str(ROOT))
    from mt5.tools.ea_paniere_test import IDEE
    mancano = [m for m in dict.fromkeys(x[1] for x in IDEE) if not (H1 / f"{m}.h1z").exists()]
    if mancano:
        pytest.skip(f"mancano le barre da 1 ora di {len(mancano)} mercati del paniere")
    res = subprocess.run([sys.executable, str(ROOT / "mt5" / "tools" / "ea_paniere_test.py")],
                         capture_output=True, text=True, cwd=ROOT, timeout=3600, env={**os.environ, "MT5_H1": str(H1)})
    assert res.returncode == 0, res.stdout[-4000:] + res.stderr[-4000:]
    assert "ESITO: OK" in res.stdout


@needs_gpp
def test_basket_ea_best_day_rule_on_a_handwritten_history(tmp_path):
    """La regola del giorno migliore dell'EA (prove a una fase), tradotta in C++, su una storia del conto scritta a
    mano: ogni risposta dell'EA e' quella della regola scritta da capo in Python."""
    sys.path.insert(0, str(ROOT))
    from mt5.tools.ea_paniere_test import prova_storia
    assert prova_storia(tmp_path)


def test_best_day_rule_check_of_the_basket_simulator():
    """Il controllo della regola del giorno migliore usato dalla prova dell'EA, su operazioni scritte a mano."""
    sys.path.insert(0, str(ROOT))
    import pandas as pd
    from mt5.tools.ea_paniere_test import regola_giorno_migliore
    D = 20000 * 86400                                       # mezzanotte del server di un giorno qualunque
    ea = pd.DataFrame({"t_in": [D - 7200, D, D + 86400, D + 2 * 86400],
                       "t_out": [D + 1800, D + 7200, D + 86400 + 7200, -1],      # alle 00:30: il giorno prima
                       "dir": [1, -1, 1, 1], "p_in": [100.0, 200.0, 100.0, 100.0],
                       "p_out": [130.0, 190.0, 105.0, 100.0], "vol": [1.0, 2.0, 4.0, 1.0]})
    # risultati chiusi: +30 il giorno prima di D, +20 il giorno D, +20 il giorno dopo; l'ultima e' ancora aperta
    oggi, ieri = D + 2 * 86400 + 7200, D + 86400 + 10800
    m = regola_giorno_migliore(ea, [(oggi, 1100.0), (oggi, 1150.0), (ieri, 1100.0)], ora=1, quota=0.5, saldo=1000.0)
    # 50% di 100 meno il giorno migliore 30; 50% di 150 meno oggi 80; 50% di 100 meno oggi 50 (chiusi prima: 50)
    assert m.tolist() == [20.0, -5.0, 0.0]


def test_ftmo_variant_is_generated_from_main_ea():
    sys.path.insert(0, str(ROOT))
    from mt5.tools.make_ftmo_variant import DST, make
    before = DST.read_text(encoding="utf-8")
    make()
    assert DST.read_text(encoding="utf-8") == before, "rigenera con mt5/tools/make_ftmo_variant.py"
