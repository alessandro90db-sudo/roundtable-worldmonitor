"""Test degli EA MT5: sintassi (g++) e logica (simulatore C++ vs versione Python)."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EA = ROOT / "mt5" / "TrendPortfolio_PropGuard.mq5"
DATA = ROOT / "data" / "raw" / "spot" / "BTCUSDT" / "1d"
GOLD = [ROOT / "data" / "raw" / "spot" / "PAXGUSDT" / "1m", ROOT / "data" / "raw" / "um" / "XAUUSDT" / "1m"]

needs_gpp = pytest.mark.skipif(shutil.which("g++") is None, reason="g++ non disponibile")


@needs_gpp
@pytest.mark.parametrize("name", ["TrendPortfolio_PropGuard.mq5", "TrendPortfolio_FTMO.mq5",
                                  "TargetPiccolo_Ritracciamento.mq5", "EsportaDati.mq5"])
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


def test_ftmo_variant_is_generated_from_main_ea():
    sys.path.insert(0, str(ROOT))
    from mt5.tools.make_ftmo_variant import DST, make
    before = DST.read_text(encoding="utf-8")
    make()
    assert DST.read_text(encoding="utf-8") == before, "rigenera con mt5/tools/make_ftmo_variant.py"
