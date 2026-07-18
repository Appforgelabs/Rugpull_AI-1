"""
snapshot_store.py — the fix for both the lag and the "store until I hit Update".

Instead of re-fetching FMP every rerun, each ticker's full analysis is computed
ONCE and frozen to disk as a snapshot (snapshots/SYMBOL.json). The UI reads the
frozen snapshot instantly on every interaction. Data only refreshes when you
explicitly hit Update for that ticker (or Update all).

This means:
  • no network calls on tab switches, slider drags, or expander clicks
  • the corridor chart and analyzer read the same frozen numbers
  • you control exactly when data changes
"""

from __future__ import annotations
import json
import time
from pathlib import Path

SNAP_DIR = Path(__file__).parent / "snapshots"
SNAP_DIR.mkdir(exist_ok=True)


def _path(sym: str) -> Path:
    return SNAP_DIR / f"{sym.upper()}.json"


def has_snapshot(sym: str) -> bool:
    return _path(sym).exists()


def load_snapshot(sym: str) -> dict | None:
    p = _path(sym)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def save_snapshot(sym: str, result: dict, price_series: list | None = None,
                  trading: dict | None = None, cvd: dict | None = None) -> dict:
    """Freeze a computed analysis + (optional) price series + trading row + cvd."""
    existing = load_snapshot(sym) or {}
    payload = {
        "symbol": sym.upper(),
        "fetched_at": int(time.time()),
        "result": result if result is not None else existing.get("result"),
        "prices": price_series if price_series is not None else existing.get("prices", []),
        "trading": trading if trading is not None else existing.get("trading"),
        "cvd": cvd if cvd is not None else existing.get("cvd"),
    }
    _path(sym).write_text(json.dumps(payload))
    return payload


def save_trading(sym: str, trading: dict) -> dict:
    """Update just the trading slice of a snapshot, preserving analyzer data."""
    return save_snapshot(sym, result=None, price_series=None, trading=trading)


def save_cvd(sym: str, cvd: dict) -> dict:
    """Update just the CVD slice of a snapshot, preserving everything else."""
    return save_snapshot(sym, result=None, price_series=None, trading=None,
                         cvd=cvd)
