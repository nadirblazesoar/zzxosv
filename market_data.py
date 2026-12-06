# free signals: https://194-242-56-10.sslip.io/m/gh
"""
Módulo de Datos de Mercado en Tiempo Real para PolitiSignal AI.
Obtiene cotizaciones y variaciones porcentuales diarias de tickers bursátiles sin dependencias pesadas.
Incluye caché en memoria para maximizar velocidad y respetar límites de red.
"""

import time
import re
from typing import Dict, Any, Optional, List
import requests

HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

# Caché en memoria: {ticker: (timestamp, data_dict)}
_QUOTE_CACHE: Dict[str, tuple[float, Dict[str, Any]]] = {}
CACHE_TTL_SECONDS = 300  # 5 minutos de caché

def clean_ticker_symbol(raw_ticker: str) -> str:
    """Limpia el símbolo del ticker eliminando $, comillas y espacios."""
    text = str(raw_ticker).strip()
    if text.startswith('$'):
        text = text[1:]
    # Mantener caracteres válidos de tickers (incluyendo puntos para IBEX o Londres ej: IBE.MC, RHM.DE)
    clean = re.sub(r'[^A-Za-z0-9\.\=\-]', '', text).upper()
    return clean

def get_ticker_quote(ticker: str) -> Optional[Dict[str, Any]]:
    """
    Obtiene la cotización actual y variación porcentual diaria de un ticker desde Yahoo Finance.
    Devuelve None si el ticker no existe o no tiene datos bursátiles.
    """
    symbol = clean_ticker_symbol(ticker)
    if not symbol or len(symbol) < 1 or len(symbol) > 10:
        return None

    # Verificar caché
    now = time.time()
    if symbol in _QUOTE_CACHE:
        cached_time, cached_data = _QUOTE_CACHE[symbol]
        if now - cached_time < CACHE_TTL_SECONDS:
            return cached_data

    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=3.5)
        if resp.status_code != 200:
            return None

        data = resp.json()
        result = data.get("chart", {}).get("result")
        if not result or not isinstance(result, list):
            return None

        meta = result[0].get("meta", {})
        price = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
        currency = meta.get("currency", "USD")

        if price is None:
            return None

        change_pct = 0.0
        if prev_close and prev_close > 0:
            change_pct = ((price - prev_close) / prev_close) * 100.0

        quote_info = {
            "symbol": symbol,
            "raw_ticker": f"${symbol}",
            "price": round(float(price), 2),
            "prev_close": round(float(prev_close), 2) if prev_close else None,
            "change_pct": round(change_pct, 2),
            "currency": currency,
            "is_positive": change_pct >= 0,
            "timestamp": now
        }

        _QUOTE_CACHE[symbol] = (now, quote_info)
        return quote_info

    except Exception:
        return None

def get_multiple_quotes(tickers: List[str], max_tickers: int = 15) -> Dict[str, Dict[str, Any]]:
    """Obtiene cotizaciones para una lista de tickers de forma rápida."""
    quotes = {}
    clean_symbols = list(dict.fromkeys([clean_ticker_symbol(t) for t in tickers if t]))[:max_tickers]
    for sym in clean_symbols:
        q = get_ticker_quote(sym)
        if q:
            quotes[sym] = q
    return quotes
