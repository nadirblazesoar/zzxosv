"""
PolitiSignal AI - Plataforma de Inteligencia Financiera y Radar de Inversión (Nivel Institucional).
Monitorización continua de declaraciones y comunicados de líderes políticos con IA (Groq).
Incluye:
- Live Financial Ticker Tape con precios en tiempo real de Yahoo Finance
- Termómetro Cuantitativo de Sentimiento (Gauge -100 a +100)
- Evolución temporal del sentimiento día a día
- Flash Macroeconómico Institucional diario generado por IA
- Módulo de Cartera y Watchlist personalizada del inversor
- Modo WAL de alto rendimiento y caching reactivo
"""

import datetime
import html
import json
import re
from typing import List, Dict, Any, Optional
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh

import config
import database as db
import analyzer
import data_fetcher
import monitor_service
import market_data

# ----------------- CONFIGURACIÓN DE PÁGINA -----------------
st.set_page_config(
    page_title="PolitiSignal AI · Terminal Institucional",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- ESTILOS GLOBALES FINANCIEROS -----------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap');
    
    html, body, [class*="css"], .stMarkdown {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    code, pre, .mono {
        font-family: 'JetBrains Mono', monospace !important;
    }

    [data-testid="stAppViewContainer"] {
        background: radial-gradient(circle at 85% 0%, #0d1b2e 0%, #080e1a 45%, #050811 100%);
    }

    .block-container {
        max-width: 1520px;
        padding-top: 2.4rem;
        padding-bottom: 3.5rem;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(56, 189, 248, 0.12);
        background-color: #070d18;
    }
    
    [data-testid="stSidebar"] > div:first-child {
        background: #070d18;
    }

    /* Live Ticker Tape */
    .ticker-tape-container {
        display: flex;
        align-items: center;
        background: rgba(11, 18, 30, 0.92);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 10px;
        padding: 10px 16px;
        margin-top: 0.6rem;
        margin-bottom: 1.5rem;
        overflow-x: auto;
        white-space: nowrap;
        gap: 12px;
        min-height: 48px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
        backdrop-filter: blur(10px);
    }
    .ticker-tape-label {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.72rem;
        font-weight: 800;
        color: #38bdf8;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.25);
        padding: 4px 10px;
        border-radius: 6px;
        letter-spacing: 0.08em;
        flex-shrink: 0;
        text-transform: uppercase;
    }
    .ticker-tape-item {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 6px;
        text-decoration: none !important;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.84rem;
        transition: all 0.15s ease;
    }
    .ticker-tape-item:hover {
        background: rgba(56, 189, 248, 0.15);
        border-color: rgba(56, 189, 248, 0.35);
        transform: translateY(-1px);
    }
    .tape-sym { font-weight: 700; color: #f8fafc; }
    .tape-price { color: #cbd5e1; }
    .tape-pos { color: #34d399; font-weight: 700; }
    .tape-neg { color: #f87171; font-weight: 700; }

    /* Hero Header */
    .hero-container {
        padding: 0.2rem 0 1.2rem 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 1.4rem;
    }
    .hero-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #38bdf8;
        background: rgba(56, 189, 248, 0.1);
        border: 1px solid rgba(56, 189, 248, 0.25);
        padding: 4px 12px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.78rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }
    .hero-title {
        color: #f8fafc;
        font-size: clamp(1.9rem, 3vw, 2.6rem);
        font-weight: 800;
        letter-spacing: -0.02em;
        line-height: 1.15;
        margin: 0;
    }
    .hero-copy {
        color: #94a3b8;
        font-size: 1.02rem;
        max-width: 860px;
        margin: 0.4rem 0 0 0;
        line-height: 1.55;
    }

    /* Tarjetas de Métricas Ejecutivas */
    .metric-card {
        background: linear-gradient(145deg, rgba(17, 26, 42, 0.85), rgba(11, 18, 30, 0.95));
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-top: 3px solid var(--accent, #38bdf8);
        border-radius: 12px;
        padding: 15px 14px;
        text-align: center;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
        backdrop-filter: blur(10px);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(56, 189, 248, 0.35);
    }
    .metric-label {
        font-size: 0.76rem;
        color: #94a3b8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 3px;
    }
    .metric-num {
        font-size: 1.95rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.1;
    }

    /* Badges y Pastillas Interactivas */
    .badge-buy {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(16, 185, 129, 0.14);
        color: #6ee7b7;
        font-weight: 700;
        padding: 5px 12px;
        border-radius: 7px;
        font-size: 0.86rem;
        margin: 3px 6px 3px 0;
        border: 1px solid rgba(16, 185, 129, 0.35);
        text-decoration: none !important;
        transition: all 0.15s ease;
    }
    .badge-buy:hover {
        background: rgba(16, 185, 129, 0.25);
        border-color: #10b981;
        color: #ffffff !important;
    }
    .badge-sell {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(244, 63, 94, 0.14);
        color: #fda4af;
        font-weight: 700;
        padding: 5px 12px;
        border-radius: 7px;
        font-size: 0.86rem;
        margin: 3px 6px 3px 0;
        border: 1px solid rgba(244, 63, 94, 0.35);
        text-decoration: none !important;
        transition: all 0.15s ease;
    }
    .badge-sell:hover {
        background: rgba(244, 63, 94, 0.25);
        border-color: #f43f5e;
        color: #ffffff !important;
    }
    .badge-asset {
        display: inline-flex;
        align-items: center;
        background: rgba(56, 189, 248, 0.12);
        color: #7dd3fc;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 0.82rem;
        font-weight: 600;
        margin: 2px 5px 2px 0;
        border: 1px solid rgba(56, 189, 248, 0.28);
    }

    /* Caja de Declaración Original */
    .quote-box {
        background: rgba(15, 23, 42, 0.5);
        border-left: 3px solid #38bdf8;
        padding: 12px 16px;
        border-radius: 0 8px 8px 0;
        color: #e2e8f0 !important;
        font-size: 0.94rem;
        line-height: 1.6;
        margin: 8px 0 12px 0;
    }

    /* Caja de Tesis Cuantitativa */
    .thesis-box {
        background: linear-gradient(135deg, rgba(14, 165, 233, 0.08), rgba(16, 185, 129, 0.06));
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 9px;
        padding: 12px 16px;
        margin: 8px 0 12px 0;
        color: #f8fafc !important;
        font-size: 0.95rem;
        line-height: 1.6;
    }

    /* Pestañas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: transparent;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        padding-bottom: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        white-space: pre-wrap;
        background-color: rgba(15, 23, 42, 0.6);
        border-radius: 8px 8px 0 0;
        gap: 8px;
        padding: 10px 14px;
        color: #94a3b8;
        font-weight: 600;
        border: 1px solid transparent;
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(56, 189, 248, 0.12) !important;
        color: #38bdf8 !important;
        border: 1px solid rgba(56, 189, 248, 0.3) !important;
        border-bottom: 2px solid #38bdf8 !important;
    }

    /* Indicador Live Pulsante */
    .pulsing-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        background: #10b981;
        border-radius: 50%;
        box-shadow: 0 0 8px #10b981;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
        70% { transform: scale(1.1); box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
        100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
    }
</style>
""", unsafe_allow_html=True)

# ----------------- CACHÉ REACTIVA DE COTIZACIONES -----------------
@st.cache_data(ttl=180)
def get_cached_quotes(symbols: tuple) -> Dict[str, Dict[str, Any]]:
    """Consulta cotizaciones bursátiles de Yahoo Finance con caché de 3 minutos."""
    return market_data.get_multiple_quotes(list(symbols), max_tickers=16)

# ----------------- FUNCIONES DE RENDERIZADO -----------------

def render_ticker_tape(top_tickers: List[str]):
    """Renderiza el ticker tape animado en la parte superior con precios en vivo."""
    if not top_tickers:
        return
    quotes = get_cached_quotes(tuple(top_tickers[:14]))
    if not quotes:
        return

    items_html = []
    for sym, q in quotes.items():
        price = q.get("price")
        pct = q.get("change_pct", 0.0)
        is_pos = q.get("is_positive", True)
        change_class = "tape-pos" if is_pos else "tape-neg"
        sign = "+" if is_pos else ""
        url = f"https://finance.yahoo.com/quote/{sym}"

        items_html.append(
            f'<a href="{url}" target="_blank" class="ticker-tape-item" title="Ver cotización de {sym} en Yahoo Finance">'
            f'<span class="tape-sym">${sym}</span> '
            f'<span class="tape-price">${price:,.2f}</span> '
            f'<span class="{change_class}">{sign}{pct:.2f}%</span>'
            f'</a>'
        )

    st.html(f"""
    <div class="ticker-tape-container">
        <div class="ticker-tape-label">
            <span class="pulsing-dot"></span>
            <span>MERCADOS EN VIVO</span>
        </div>
        {"".join(items_html)}
    </div>
    """)

def render_buy_badges_with_quotes(items: list, live_quotes: Dict[str, Dict[str, Any]]):
    """Renderiza badges de compra mostrando cotización en vivo si está disponible."""
    if not items:
        st.caption("Ninguna detectada")
        return
    badges_html = []
    for g in items:
        name = str(g).strip()
        sym = market_data.clean_ticker_symbol(name)
        url = f"https://finance.yahoo.com/quote/{sym}" if sym else ""
        safe_name = html.escape(name)
        quote = live_quotes.get(sym) if sym else None

        if quote:
            price = quote["price"]
            pct = quote["change_pct"]
            sign = "+" if quote["is_positive"] else ""
            color = "#34d399" if quote["is_positive"] else "#f87171"
            badges_html.append(
                f'<a href="{url}" target="_blank" class="badge-buy" title="Ver cotización de {safe_name}">'
                f'📈 <strong>{safe_name}</strong> '
                f'<span style="font-family:monospace; color:#cbd5e1;">${price:,.2f}</span> '
                f'<span style="font-family:monospace; color:{color}; font-weight:700;">({sign}{pct:.2f}%)</span> ↗</a>'
            )
        elif url:
            badges_html.append(f'<a href="{url}" target="_blank" class="badge-buy" title="Ver {safe_name}">📈 {safe_name} ↗</a>')
        else:
            badges_html.append(f'<span class="badge-buy">📈 {safe_name}</span>')
    
    st.html(f'<div style="display:flex; flex-wrap:wrap; gap:5px; margin:4px 0;">{"".join(badges_html)}</div>')

def render_sell_badges_with_quotes(items: list, live_quotes: Dict[str, Dict[str, Any]]):
    """Renderiza badges de venta mostrando cotización en vivo si está disponible."""
    if not items:
        st.caption("Ninguna detectada")
        return
    badges_html = []
    for p in items:
        name = str(p).strip()
        sym = market_data.clean_ticker_symbol(name)
        url = f"https://finance.yahoo.com/quote/{sym}" if sym else ""
        safe_name = html.escape(name)
        quote = live_quotes.get(sym) if sym else None

        if quote:
            price = quote["price"]
            pct = quote["change_pct"]
            sign = "+" if quote["is_positive"] else ""
            color = "#34d399" if quote["is_positive"] else "#f87171"
            badges_html.append(
                f'<a href="{url}" target="_blank" class="badge-sell" title="Ver cotización de {safe_name}">'
                f'📉 <strong>{safe_name}</strong> '
                f'<span style="font-family:monospace; color:#cbd5e1;">${price:,.2f}</span> '
                f'<span style="font-family:monospace; color:{color}; font-weight:700;">({sign}{pct:.2f}%)</span> ↗</a>'
            )
        elif url:
            badges_html.append(f'<a href="{url}" target="_blank" class="badge-sell" title="Ver {safe_name}">📉 {safe_name} ↗</a>')
        else:
            badges_html.append(f'<span class="badge-sell">📉 {safe_name}</span>')
            
    st.html(f'<div style="display:flex; flex-wrap:wrap; gap:5px; margin:4px 0;">{"".join(badges_html)}</div>')

def render_asset_badges(items: list):
    """Renderiza pastillas de sectores/activos afectados."""
    if not items:
        return
    inner = "".join([f'<span class="badge-asset">🏷️ {html.escape(str(a))}</span>' for a in items])
    st.html(f'<div style="display:flex; flex-wrap:wrap; gap:4px; margin:4px 0;">{inner}</div>')

def render_quote_text(value: object):
    """Muestra el texto de la declaración original con alto contraste."""
    safe = html.escape(str(value or "").strip())
    st.html(f'<div class="quote-box">"{safe}"</div>')

def render_thesis_text(value: object):
    """Muestra la tesis cuantitativa con resaltado visual claro."""
    safe = html.escape(str(value or "").strip())
    st.html(f'<div class="thesis-box"><strong style="color:#38bdf8;">💡 Tesis y Catalizador de Inversión:</strong> {safe}</div>')

def format_sync_time(value: str) -> str:
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%d/%m · %H:%M")
    except (TypeError, ValueError):
        return value or "Aún no disponible"

# ----------------- INICIALIZACIÓN Y PERSISTENCIA -----------------
db.init_db()
monitor_service.ensure_worker_running()

# Recuperar configuración persistente guardada en SQLite
saved_api_key = db.get_setting("api_key", config.GROQ_API_KEY)
saved_model = db.get_setting("selected_model", config.GROQ_MODEL)

if "api_key" not in st.session_state:
    st.session_state.api_key = saved_api_key

if "selected_model" not in st.session_state:
    st.session_state.selected_model = saved_model

def execute_feed_scan():
    """Lanza una sincronización manual usando el motor compartido."""
    return monitor_service.scan_once(
        api_key=st.session_state.api_key,
        model=st.session_state.selected_model,
    )

# ----------------- BARRA LATERAL FINANCIERA -----------------
with st.sidebar:
    st.html("""
    <div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">
        <span style="font-size:1.8rem;">🏛️</span>
        <div>
            <h2 style="margin:0; font-size:1.25rem; color:#f8fafc; font-weight:800; letter-spacing:-0.02em;">PolitiSignal AI</h2>
            <div style="font-size:0.75rem; color:#38bdf8; font-weight:600; text-transform:uppercase; letter-spacing:0.06em;">Terminal Cuantitativo</div>
        </div>
    </div>
    """)
    st.caption("Inteligencia Financiera & Señales de Mercado en Vivo")
    
    st.markdown("---")
    st.subheader("⚡ Monitor Autónomo 24/7")
    
    monitor_status = monitor_service.get_monitor_status()
    auto_refresh = st.toggle(
        "Servicio Background Activo",
        value=monitor_status["enabled"],
        help="Proceso independiente que sigue monitorizando en segundo plano 24/7 aunque cierres el navegador.",
    )
    
    refresh_options = {
        "2 minutos": 2,
        "5 minutos (óptimo)": 5,
        "10 minutos": 10,
        "15 minutos": 15,
        "30 minutos": 30
    }
    selected_refresh = st.selectbox(
        "Frecuencia de Escaneo",
        options=list(refresh_options.keys()),
        index=list(refresh_options.values()).index(monitor_status["interval_minutes"]) if monitor_status["interval_minutes"] in refresh_options.values() else 1,
        disabled=not auto_refresh
    )
    refresh_minutes = refresh_options[selected_refresh]
    if auto_refresh != monitor_status["enabled"] or refresh_minutes != monitor_status["interval_minutes"]:
        monitor_service.set_monitor_preferences(auto_refresh, refresh_minutes)
        monitor_status = monitor_service.get_monitor_status()

    # Refresco visual de UI
    st_autorefresh(interval=60 * 1000, key="ui_data_refresh")
    if auto_refresh:
        worker_state = "en ejecución" if monitor_status["running"] else "iniciándose"
        st.html(f"""
        <div style="display:flex; align-items:center; gap:6px; font-size:0.8rem; color:#6ee7b7; margin-top:4px;">
            <span class="pulsing-dot"></span>
            <span>Monitor activo ({worker_state})</span>
        </div>
        <div style="font-size:0.76rem; color:#94a3b8; margin-top:3px;">
            Última sinc: <strong>{format_sync_time(monitor_status['last_sync'])}</strong> · {html.escape(monitor_status['last_result'])}
        </div>
        """)
        if monitor_status["last_error"]:
            st.warning(monitor_status["last_error"])
    else:
        st.caption("⚪ Monitor en segundo plano pausado")

    st.markdown("---")
    st.subheader("📊 Cuota y Estado de Groq")
    
    quota_info = analyzer.get_quota_info(st.session_state.api_key, model=st.session_state.selected_model)
    lim_tok = quota_info.get("limit_tokens", 8000) or 8000
    rem_tok = quota_info.get("remaining_tokens", 8000) or 8000
    tok_pct = max(0.0, min(1.0, rem_tok / lim_tok))

    if rem_tok < 1500:
        quota_badge = '<span style="background:rgba(239,68,68,0.2); color:#fca5a5; font-size:0.72rem; padding:2px 8px; border-radius:4px; font-weight:700;">🔴 CUOTA BAJA</span>'
    elif rem_tok < 3500:
        quota_badge = '<span style="background:rgba(245,158,11,0.2); color:#fde68a; font-size:0.72rem; padding:2px 8px; border-radius:4px; font-weight:700;">🟡 MODERADO</span>'
    else:
        quota_badge = '<span style="background:rgba(16,185,129,0.2); color:#6ee7b7; font-size:0.72rem; padding:2px 8px; border-radius:4px; font-weight:700;">🟢 ÓPTIMO</span>'

    st.html(f"""
    <div style="background:#0b1322; border:1px solid rgba(56,189,248,0.2); border-radius:8px; padding:10px 12px; margin-bottom:10px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span style="font-size:0.78rem; font-weight:700; color:#cbd5e1;">ESTADO MOTOR</span>
            {quota_badge}
        </div>
        <div style="display:flex; justify-content:space-between; font-size:0.78rem; margin-bottom:2px;">
            <span style="color:#94a3b8;">Tokens / Min (TPM):</span>
            <span style="color:#38bdf8; font-weight:700;">{rem_tok:,} / {lim_tok:,}</span>
        </div>
    </div>
    """)
    st.progress(tok_pct)

    active_disp_model = st.session_state.selected_model or quota_info.get("active_model", config.GROQ_MODEL)
    st.caption(f"⚡ **Modelo Activo:** `{active_disp_model}`")

    st.markdown("---")
    st.subheader("⚙️ Motor de IA")
    
    api_key_input = st.text_input(
        "Groq API Key",
        value=st.session_state.api_key,
        type="password",
        help="Clave gratuita de Groq (https://console.groq.com/keys)"
    )
    if api_key_input != st.session_state.api_key:
        st.session_state.api_key = api_key_input
        db.set_setting("api_key", api_key_input)

    available_models = analyzer.get_available_models(st.session_state.api_key)
    current_persisted_model = st.session_state.selected_model
    def_idx = 0
    if current_persisted_model in available_models:
        def_idx = available_models.index(current_persisted_model)
    elif "openai/gpt-oss-120b" in available_models:
        def_idx = available_models.index("openai/gpt-oss-120b")
    elif "qwen/qwen3.8-27b" in available_models:
        def_idx = available_models.index("qwen/qwen3.8-27b")

    chosen_model = st.selectbox(
        "Modelo Principal",
        options=available_models,
        index=def_idx,
        help="Persiste automáticamente. Si se agotan los tokens, el sistema conmuta sin interrupciones."
    )

    if chosen_model != st.session_state.selected_model:
        st.session_state.selected_model = chosen_model
        db.set_setting("selected_model", chosen_model)
        analyzer.reset_quota_info(chosen_model)
        analyzer.set_active_model_info(chosen_model)
        st.toast(f"Modelo actualizado a {chosen_model}", icon="🔄")
        st.rerun()

    st.markdown("---")
    st.subheader("🔍 Filtros de Mercado")

    time_filter = st.selectbox(
        "Ventana Temporal",
        options=["Todo el Historial", "Últimas 24 Horas", "Últimas 48 Horas", "Últimos 7 Días", "Últimos 30 Días"]
    )

    user_watchlist_active = db.get_watchlist()
    filter_by_watchlist = False
    if user_watchlist_active:
        filter_by_watchlist = st.checkbox(
            f"💼 Filtrar solo mi Watchlist ({len(user_watchlist_active)})",
            value=False,
            help="Muestra exclusivamente noticias y señales que afecten a los activos de tu cartera."
        )

    authors = ["Todos"] + db.get_distinct_authors()
    selected_author = st.selectbox("Líder / Organismo", options=authors)

    recs = ["Todas", "Invertir", "No invertir / Vender", "Sin interés"]
    selected_rec = st.selectbox("Señal de Inversión", options=recs)

    relevances = ["Todas", "Alta", "Media", "Baja"]
    selected_relevance = st.selectbox("Nivel de Impacto", options=relevances)

    sentiments = ["Todos", "Alcista", "Bajista", "Neutro"]
    selected_sentiment = st.selectbox("Sentimiento Macro", options=sentiments)

    search_query = st.text_input("Buscar Ticker, Empresa o Noticia", placeholder="Ej: $NVDA, Aranceles, IBEX, BCE...")

    st.markdown("---")
    st.subheader("🛠️ Exportar")
    all_data_export = db.get_all_analyses(limit=3000)
    if all_data_export:
        df_export = pd.DataFrame(all_data_export)
        csv_file = df_export.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Base de Datos (CSV)",
            data=csv_file,
            file_name="politisignal_terminal_data.csv",
            mime="text/csv",
            use_container_width=True
        )
        json_file = json.dumps(all_data_export, ensure_ascii=False, indent=2).encode('utf-8')
        st.download_button(
            label="📥 Base de Datos (JSON)",
            data=json_file,
            file_name="politisignal_terminal_data.json",
            mime="application/json",
            use_container_width=True
        )

# ----------------- EXTRAER TICKERS CALIENTES PARA LIVE TICKER TAPE -----------------
recent_for_tape = db.get_investment_opportunities(limit=40)
tape_tickers_set = set()
for r in recent_for_tape:
    for g in r.get("activos_ganadores", []):
        sym = market_data.clean_ticker_symbol(g)
        if sym and len(sym) <= 5:
            tape_tickers_set.add(sym)
    for p in r.get("activos_perdedores", []):
        sym = market_data.clean_ticker_symbol(p)
        if sym and len(sym) <= 5:
            tape_tickers_set.add(sym)

# Lista prioritaria con tickers calientes
default_tickers = ["NVDA", "SPY", "TSLA", "MSFT", "AMZN", "AAPL", "BA", "CAT", "LVMH"]
final_tape_tickers = list(tape_tickers_set)[:10] + [t for t in default_tickers if t not in tape_tickers_set]
live_market_quotes = get_cached_quotes(tuple(final_tape_tickers[:14]))

# Renderizar Ticker Tape en la cabecera
render_ticker_tape(final_tape_tickers[:14])

# ----------------- CABECERA HERO Y MÉTRICAS -----------------
st.html("""
<div class="hero-container">
    <div class="hero-eyebrow">
        <span class="pulsing-dot"></span>
        <span>Inteligencia Política Cuantitativa · Señales de Trading & Cotizaciones en Vivo</span>
    </div>
    <h1 class="hero-title">Radar de Inversión y Tesis de Mercado</h1>
    <p class="hero-copy">Convierte comunicados oficiales, decisiones de bancos centrales y declaraciones de líderes en órdenes cuantificadas de compra, venta y gestión de riesgos en tiempo real.</p>
</div>
""")

metrics = db.get_metrics()
m1, m2, m3, m4, m5 = st.columns(5)

with m1:
    st.markdown(f"""
    <div class="metric-card" style="--accent:#38bdf8;">
        <div class="metric-label">Noticias Evaluadas</div>
        <div class="metric-num">{metrics['total_posts']}</div>
    </div>
    """, unsafe_allow_html=True)
with m2:
    st.markdown(f"""
    <div class="metric-card" style="--accent:#10b981;">
        <div class="metric-label">🟢 Señales Compra</div>
        <div class="metric-num">{metrics['total_invertir']}</div>
    </div>
    """, unsafe_allow_html=True)
with m3:
    st.markdown(f"""
    <div class="metric-card" style="--accent:#f43f5e;">
        <div class="metric-label">🔴 Señales Venta / Riesgo</div>
        <div class="metric-num">{metrics['total_no_invertir']}</div>
    </div>
    """, unsafe_allow_html=True)
with m4:
    st.markdown(f"""
    <div class="metric-card" style="--accent:#f59e0b;">
        <div class="metric-label">⚡ Alto Impacto</div>
        <div class="metric-num">{metrics['total_alta_relevancia']}</div>
    </div>
    """, unsafe_allow_html=True)
with m5:
    st.markdown(f"""
    <div class="metric-card" style="--accent:#64748b;">
        <div class="metric-label">⚪ Sin Interés Bursátil</div>
        <div class="metric-num">{metrics['total_sin_interes']}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- APLICAR FILTRO DE FECHA TEMPORAL -----------------
def apply_time_filter(data_list: List[Dict[str, Any]], filter_type: str) -> List[Dict[str, Any]]:
    if filter_type == "Todo el Historial" or not data_list:
        return data_list
    now = datetime.datetime.now()
    if filter_type == "Últimas 24 Horas":
        cutoff = (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    elif filter_type == "Últimas 48 Horas":
        cutoff = (now - datetime.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
    elif filter_type == "Últimos 7 Días":
        cutoff = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    elif filter_type == "Últimos 30 Días":
        cutoff = (now - datetime.timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
    else:
        return data_list
    return [d for d in data_list if str(d.get("fecha", "")) >= cutoff]

# ----------------- PESTAÑAS PRINCIPALES -----------------
user_watchlist = db.get_watchlist()
wl_badge = f"({len(user_watchlist)})" if user_watchlist else ""

tab_radar, tab_watchlist, tab_analytics, tab_feed, tab_scan, tab_manual, tab_sources = st.tabs([
    "🎯 Radar de Inversión",
    f"💼 Mi Watchlist {wl_badge}",
    "📈 Analítica & Termómetro",
    "📊 Feed Histórico Completo",
    "🔄 Centro de Sincronización",
    "✍️ Analizador a Demanda",
    "📋 Fuentes de Inteligencia"
])

# ================= TAB 1: RADAR DE EMPRESAS =================
with tab_radar:
    # Módulo Flash Macroeconómico IA
    latest_briefing = db.get_latest_macro_briefing()
    with st.expander("📋 FLASH MACROECONÓMICO DEL DÍA (HEDGE FUND MEMO · IA)", expanded=latest_briefing is not None):
        col_br1, col_br2 = st.columns([3, 1])
        with col_br1:
            if latest_briefing:
                st.caption(f"🕒 Memorándum generado: `{latest_briefing['created_at']}`")
                st.markdown(latest_briefing["content"])
            else:
                st.info("Aún no se ha generado el Flash Macroeconómico de hoy. Pulsa el botón para que Groq analice todas las señales y elabore el memorándum estratégico.")
        with col_br2:
            if st.button("🚀 Generar / Actualizar Flash", type="primary", use_container_width=True):
                if not st.session_state.api_key:
                    st.error("Configura tu clave de Groq.")
                else:
                    with st.spinner("Sintetizando informe macroeconómico con IA..."):
                        top_recent = db.get_investment_opportunities(limit=15)
                        memo_text = analyzer.generate_macro_briefing(
                            top_recent,
                            api_key=st.session_state.api_key,
                            model=st.session_state.selected_model
                        )
                        db.save_macro_briefing(memo_text)
                        st.toast("Flash Macroeconómico generado", icon="📋")
                        st.rerun()

            if latest_briefing:
                st.download_button(
                    label="📥 Descargar (.md)",
                    data=latest_briefing["content"],
                    file_name=f"macro_memo_{datetime.date.today()}.md",
                    mime="text/markdown",
                    use_container_width=True
                )

    st.markdown("---")
    st.subheader("🎯 Resumen Ejecutivo: Tesis de Compra vs Activos a Evitar")
    st.caption("Consolidación en tiempo real de empresas con catalizadores alcistas (COMPRAR) vs perjudicadas por medidas geopolíticas (VENDER).")

    company_summaries = db.get_company_summaries(limit=120)
    compras_list = apply_time_filter(company_summaries.get("compras", []), time_filter)
    ventas_list = apply_time_filter(company_summaries.get("ventas", []), time_filter)

    if filter_by_watchlist and user_watchlist_active:
        clean_wl = set([t.upper().replace("$", "").strip() for t in user_watchlist_active])
        compras_list = [c for c in compras_list if market_data.clean_ticker_symbol(c.get("Empresa / Ticker", "")) in clean_wl]
        ventas_list = [v for v in ventas_list if market_data.clean_ticker_symbol(v.get("Empresa / Ticker", "")) in clean_wl]

    col_res1, col_res2 = st.columns(2)

    with col_res1:
        st.markdown("### 🟢 Oportunidades de COMPRA (Largo)")
        if compras_list:
            df_compras = pd.DataFrame(compras_list)
            st.dataframe(
                df_compras[["Fecha Publicación", "Empresa / Ticker", "Impulsor Político", "Impacto", "Tesis / Catalizador"]],
                column_config={
                    "Empresa / Ticker": st.column_config.TextColumn("Empresa / Ticker", width="medium"),
                    "Impulsor Político": st.column_config.TextColumn("Fuente Político", width="small"),
                    "Impacto": st.column_config.TextColumn("Impacto", width="small"),
                    "Tesis / Catalizador": st.column_config.TextColumn("Tesis Cuantitativa", width="large"),
                    "Fecha Publicación": st.column_config.TextColumn("Fecha", width="small")
                },
                hide_index=True,
                height=300,
                use_container_width=True
            )
        else:
            st.info("No hay órdenes de compra activas en la ventana de tiempo seleccionada.")

    with col_res2:
        st.markdown("### 🔴 Activos en RIESGO / VENTA (Corto o Evitar)")
        if ventas_list:
            df_ventas = pd.DataFrame(ventas_list)
            st.dataframe(
                df_ventas[["Fecha Publicación", "Empresa / Ticker", "Impulsor Político", "Impacto", "Riesgo / Motivo"]],
                column_config={
                    "Empresa / Ticker": st.column_config.TextColumn("Empresa / Ticker", width="medium"),
                    "Impulsor Político": st.column_config.TextColumn("Fuente Político", width="small"),
                    "Impacto": st.column_config.TextColumn("Impacto", width="small"),
                    "Riesgo / Motivo": st.column_config.TextColumn("Motivo de Riesgo", width="large"),
                    "Fecha Publicación": st.column_config.TextColumn("Fecha", width="small")
                },
                hide_index=True,
                height=300,
                use_container_width=True
            )
        else:
            st.info("No hay alertas de venta o riesgo activas en esta ventana temporal.")

    st.markdown("---")
    st.subheader("📋 Señales Detalladas Recientes")

    investment_signals = apply_time_filter(db.get_investment_opportunities(limit=60), time_filter)
    if filter_by_watchlist and user_watchlist_active:
        clean_wl = set([t.upper().replace("$", "").strip() for t in user_watchlist_active])
        investment_signals = [
            s for s in investment_signals 
            if clean_wl.intersection([market_data.clean_ticker_symbol(a) for a in (s.get("activos_ganadores", []) + s.get("activos_perdedores", []) + s.get("activos_afectados", []))])
        ]

    if not investment_signals:
        st.info("No hay señales de inversión registradas para el filtro seleccionado.")
    else:
        st.caption(f"Mostrando {min(len(investment_signals), 15)} señales relevantes ordenadas por fecha.")
        for index, item in enumerate(investment_signals[:15]):
            rec = item.get("recomendacion", "Sin interés")
            is_buy = (rec == "Invertir")
            label_color = "#10b981" if is_buy else "#f43f5e"
            label_text = "🟢 COMPRA / ALCISTA" if is_buy else "🔴 VENTA / RIESGO"
            author = item.get("autor", "Fuente desconocida")
            fecha_pub = item.get("fecha", "")
            
            with st.expander(f"{label_text} · {author} · {fecha_pub}", expanded=(index < 2)):
                st.html(f"""
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
                    <div style="display:flex; align-items:center; gap:8px;">
                        <span style="background:{label_color}22; color:{label_color}; border:1px solid {label_color}55; padding:3px 10px; border-radius:6px; font-weight:700; font-size:0.85rem;">
                            {label_text}
                        </span>
                        <strong style="color:#f8fafc; font-size:1rem;">{html.escape(author)}</strong>
                        <span style="color:#94a3b8; font-size:0.85rem;">({html.escape(item.get('plataforma', ''))})</span>
                    </div>
                    <div style="font-size:0.82rem; color:#94a3b8;">
                        📅 <strong>{html.escape(fecha_pub)}</strong> · Impacto: <span style="color:#f59e0b; font-weight:600;">{html.escape(item.get('nivel_relevancia', 'Media'))}</span>
                    </div>
                </div>
                """)

                if item.get("url"):
                    st.link_button("Ver comunicado oficial completo ↗", item["url"], width="content")

                st.caption("📌 Declaración Oficial:")
                render_quote_text(item.get("texto"))

                tesis = item.get("tesis_inversion") or item.get("justificacion")
                render_thesis_text(tesis)

                ganadores = item.get("activos_ganadores", [])
                perdedores = item.get("activos_perdedores", [])

                c_buy, c_sell = st.columns(2)
                with c_buy:
                    st.markdown("##### 🟢 Tickers Favorecidos (Cotización en Vivo):")
                    render_buy_badges_with_quotes(ganadores, live_market_quotes)
                with c_sell:
                    st.markdown("##### 🔴 Tickers Perjudicados (Cotización en Vivo):")
                    render_sell_badges_with_quotes(perdedores, live_market_quotes)

# ================= TAB 2: MI WATCHLIST / CARTERA =================
with tab_watchlist:
    st.subheader("💼 Mi Cartera de Seguimiento (Watchlist)")
    st.caption("Introduce las empresas o tickers de tu cartera personal. PolitiSignal AI filtrará exclusivamente las noticias y regulaciones políticas que las impactan.")

    col_w1, col_w2 = st.columns([3, 1])
    with col_w1:
        new_ticker_input = st.text_input(
            "Añadir Ticker a mi Cartera",
            placeholder="Ej: $NVDA, $TSLA, $AAPL, $MSFT, $IBE.MC, $SAN.MC, $AMZN..."
        )
    with col_w2:
        st.write("")
        st.write("")
        if st.button("➕ Añadir a Cartera", type="primary", use_container_width=True):
            if new_ticker_input:
                for t in re.split(r"[,; ]+", new_ticker_input):
                    if t.strip():
                        db.add_to_watchlist(t.strip())
                st.toast("Activos añadidos a tu Watchlist", icon="💼")
                st.rerun()

    # Mostrar tickers actuales en la Watchlist
    current_wl = db.get_watchlist()
    if not current_wl:
        st.info("Tu cartera de seguimiento está vacía. Añade tickers arriba o haz clic en sugerencias:")
        sugg_col1, sugg_col2, sugg_col3, sugg_col4 = st.columns(4)
        with sugg_col1:
            if st.button("+ Añadir $NVDA", use_container_width=True):
                db.add_to_watchlist("NVDA")
                st.rerun()
        with sugg_col2:
            if st.button("+ Añadir $TSLA", use_container_width=True):
                db.add_to_watchlist("TSLA")
                st.rerun()
        with sugg_col3:
            if st.button("+ Añadir $SPY", use_container_width=True):
                db.add_to_watchlist("SPY")
                st.rerun()
        with sugg_col4:
            if st.button("+ Añadir $MSFT", use_container_width=True):
                db.add_to_watchlist("MSFT")
                st.rerun()
    else:
        st.markdown("##### 📌 Activos en Seguimiento Activo:")
        wl_quotes = get_cached_quotes(tuple(current_wl))

        cols = st.columns(min(len(current_wl), 5))
        for idx, ticker in enumerate(current_wl):
            col = cols[idx % 5]
            sym = market_data.clean_ticker_symbol(ticker)
            q = wl_quotes.get(sym)
            with col:
                with st.container(border=True):
                    st.markdown(f"**{ticker}**")
                    if q:
                        price = q["price"]
                        pct = q["change_pct"]
                        is_pos = q["is_positive"]
                        color = "#10b981" if is_pos else "#f43f5e"
                        sign = "+" if is_pos else ""
                        st.markdown(f"### ${price:,.2f}")
                        st.markdown(f"<span style='color:{color}; font-weight:700;'>{sign}{pct:.2f}% hoy</span>", unsafe_allow_html=True)
                    else:
                        st.caption("Sin cotización")
                    if st.button("🗑️ Quitar", key=f"del_{ticker}"):
                        db.remove_from_watchlist(ticker)
                        st.rerun()

        st.markdown("---")
        st.subheader("🎯 Impacto Político Específico sobre tus Activos")

        matched_signals = db.get_watchlist_signals(current_wl, limit=30)
        if not matched_signals:
            st.success("🟢 No se han detectado alertas políticas ni riesgos recientes que afecten directamente a tus activos en seguimiento.")
        else:
            st.caption(f"Se han detectado {len(matched_signals)} publicaciones políticas con impacto directo en tu cartera:")
            for index, item in enumerate(matched_signals):
                rec = item.get("recomendacion", "Sin interés")
                is_buy = (rec == "Invertir")
                is_sell = ("No invertir" in rec or "Vender" in rec)
                label_text = "🟢 COMPRA / ALCISTA" if is_buy else ("🔴 VENTA / RIESGO" if is_sell else "⚪ IMPACTO NEUTRO")
                
                with st.expander(f"{label_text} · {item.get('autor')} · {item.get('fecha')}", expanded=index < 2):
                    st.markdown(f"**Fuente:** {item.get('autor')} ({item.get('plataforma')}) | 📅 `{item.get('fecha')}`")
                    st.caption("📌 Declaración:")
                    render_quote_text(item.get("texto"))
                    render_thesis_text(item.get("tesis_inversion") or item.get("justificacion"))
                    
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown("##### 🟢 Favorecidos:")
                        render_buy_badges_with_quotes(item.get("activos_ganadores", []), live_market_quotes)
                    with c2:
                        st.markdown("##### 🔴 Perjudicados:")
                        render_sell_badges_with_quotes(item.get("activos_perdedores", []), live_market_quotes)

        st.markdown("---")
        st.subheader("🔬 Scanner & Stress Tester de Exposición por Activo")
        st.caption("Evalúa el balance total histórico de amenazas y oportunidades políticas para cualquier ticker o activo del mercado:")

        col_ast1, col_ast2 = st.columns([2, 3])
        with col_ast1:
            default_scan_sym = current_wl[0].replace("$", "") if current_wl else "NVDA"
            target_scan_sym = st.text_input("Ticker o Activo a Testear", value=default_scan_sym, key="stress_ticker")
            if target_scan_sym:
                intel = db.get_asset_intelligence(target_scan_sym)
                if intel and intel.get("total_mentions", 0) > 0:
                    bias = intel["net_bias"]
                    bias_label = "🟢 Sesgo Favorable (Alcista)" if bias > 15 else ("🔴 Sesgo Adverso (Bajista)" if bias < -15 else "🟡 Sesgo Equilibrado")
                    st.metric("Net Political Bias", f"{bias:+.1f}%", f"{intel['buy_signals']} compras vs {intel['sell_signals']} ventas")
                    st.markdown(f"Diagnóstico: **{bias_label}** · Total eventos: **{intel['total_mentions']}**")
                else:
                    st.info(f"No se han registrado menciones directas aún para {target_scan_sym}.")
        with col_ast2:
            if target_scan_sym:
                intel = db.get_asset_intelligence(target_scan_sym)
                if intel and intel.get("catalysts"):
                    st.markdown("##### 💡 Catalizadores Clave Detectados:")
                    for c in intel["catalysts"][:3]:
                        st.markdown(f"- {c}")

# ================= TAB 3: ANALÍTICA & TERMÓMETRO =================
with tab_analytics:
    st.subheader("📈 Analítica Cuantitativa y Termómetro de Mercado")

    col_gauge, col_macro = st.columns([1, 1])

    with col_gauge:
        # Termómetro de Sentimiento Político (Gauge de -100 a +100)
        alcistas = metrics["total_alcistas"]
        bajistas = metrics["total_bajistas"]
        neutros = metrics["total_sin_interes"]
        tot_dir = alcistas + bajistas
        sentiment_score = int(((alcistas - bajistas) / max(1, tot_dir)) * 100) if tot_dir > 0 else 0

        if sentiment_score >= 25:
            gauge_color = "#10b981"
            sentiment_title = "🟢 ALCISTA / APETITO POR RIESGO"
        elif sentiment_score <= -25:
            gauge_color = "#f43f5e"
            sentiment_title = "🔴 BAJISTA / AVERSIÓN AL RIESGO"
        else:
            gauge_color = "#f59e0b"
            sentiment_title = "🟡 NEUTRO / EXPECTANTE"

        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=sentiment_score,
            number={"prefix": ("+" if sentiment_score > 0 else ""), "suffix": " pts", "font": {"size": 34, "color": "#f8fafc"}},
            title={"text": f"<b>Termómetro de Sentimiento Político</b><br><span style='color:{gauge_color}; font-size:13px; font-weight:700;'>{sentiment_title}</span>", "font": {"color": "#e2e8f0", "size": 15}},
            gauge={
                "axis": {"range": [-100, 100], "tickwidth": 1, "tickcolor": "#94a3b8"},
                "bar": {"color": gauge_color, "thickness": 0.32},
                "bgcolor": "rgba(15,23,42,0.8)",
                "borderwidth": 1,
                "bordercolor": "rgba(255,255,255,0.1)",
                "steps": [
                    {"range": [-100, -25], "color": "rgba(244, 63, 94, 0.2)"},
                    {"range": [-25, 25], "color": "rgba(245, 158, 11, 0.16)"},
                    {"range": [25, 100], "color": "rgba(16, 185, 129, 0.2)"}
                ]
            }
        ))
        fig_gauge.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            height=270,
            margin=dict(t=50, b=10, l=30, r=30)
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_macro:
        # Distribución de Señales
        df_an = pd.DataFrame(db.get_all_analyses(limit=600))
        if not df_an.empty:
            rec_counts = df_an["recomendacion"].value_counts().reset_index()
            rec_counts.columns = ["Recomendación", "Cantidad"]
            fig_rec = px.pie(
                rec_counts,
                values="Cantidad",
                names="Recomendación",
                title="Distribución de Señales de Trading",
                hole=0.48,
                color="Recomendación",
                color_discrete_map={
                    "Invertir": "#10b981",
                    "No invertir / Vender": "#f43f5e",
                    "Sin interés": "#64748b"
                }
            )
            fig_rec.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                height=270,
                font=dict(color="#e2e8f0"),
                margin=dict(t=50, b=10, l=20, r=20)
            )
            st.plotly_chart(fig_rec, use_container_width=True)

    # Evolución Temporal del Sentimiento
    st.markdown("#### 📅 Evolución Diaria del Sentimiento Político")
    timeline = db.get_sentiment_timeline(days=25)
    if timeline:
        df_time = pd.DataFrame(timeline)
        fig_time = px.bar(
            df_time,
            x="dia",
            y=["alcistas", "bajistas", "neutros"],
            title="Señales Geopolíticas por Día",
            labels={"value": "Cantidad de Declaraciones", "dia": "Fecha", "variable": "Sentimiento"},
            color_discrete_map={
                "alcistas": "#10b981",
                "bajistas": "#f43f5e",
                "neutros": "#475569"
            },
            barmode="group"
        )
        fig_time.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(11,18,30,0.5)",
            font=dict(color="#e2e8f0", family="Inter, sans-serif"),
            margin=dict(t=45, b=25, l=25, r=25),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
    # Top Activos con Presión Política Cuantitativa
    st.markdown("#### 🎯 Balance de Presión Política por Activo (Top 12 Tickers)")
    top_assets = db.get_top_mentioned_assets(limit=12)
    if top_assets:
        df_assets = pd.DataFrame(top_assets)
        fig_assets = go.Figure()
        fig_assets.add_trace(go.Bar(
            y=df_assets["ticker"],
            x=df_assets["buys"],
            name="Señales Compra / Favorecido",
            orientation="h",
            marker=dict(color="#10b981")
        ))
        fig_assets.add_trace(go.Bar(
            y=df_assets["ticker"],
            x=df_assets["sells"],
            name="Señales Venta / Riesgo",
            orientation="h",
            marker=dict(color="#f43f5e")
        ))
        fig_assets.update_layout(
            barmode="stack",
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(11,18,30,0.5)",
            font=dict(color="#e2e8f0"),
            title="Presión Alcista (Verde) vs Bajista (Rojo) por Ticker",
            margin=dict(t=45, b=25, l=25, r=25),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            yaxis={'categoryorder': 'total ascending'}
        )
        st.plotly_chart(fig_assets, use_container_width=True)
    else:
        all_data_an = db.get_all_analyses(limit=600)
        ticker_list = []
        for d in all_data_an:
            for g in d.get("activos_ganadores", []):
                ticker_list.append(g)
            for p in d.get("activos_perdedores", []):
                ticker_list.append(p)
            for a in d.get("activos_afectados", []):
                ticker_list.append(a)

        if ticker_list:
            df_t = pd.DataFrame(ticker_list, columns=["Activo"])
            top_t = df_t["Activo"].value_counts().head(12).reset_index()
            top_t.columns = ["Activo / Ticker", "Menciones"]
            fig_t = px.bar(
                top_t,
                x="Menciones",
                y="Activo / Ticker",
                orientation="h",
                title="Top 12 Activos con Mayor Impacto Geopolítico",
                color="Menciones",
                color_continuous_scale="Blues"
            )
            fig_t.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(11,18,30,0.5)",
                font=dict(color="#e2e8f0"),
                margin=dict(t=45, b=25, l=25, r=25),
                yaxis={'categoryorder': 'total ascending'}
            )
            st.plotly_chart(fig_t, use_container_width=True)

# ================= TAB 4: FEED COMPLETO =================
with tab_feed:
    st.subheader("📊 Feed Histórico Completo de Publicaciones")
    
    filtered_items = apply_time_filter(
        db.get_all_analyses(
            limit=80,
            autor=selected_author,
            recomendacion=selected_rec,
            nivel_relevancia=selected_relevance,
            sentimiento=selected_sentiment,
            busqueda=search_query
        ),
        time_filter
    )

    if filter_by_watchlist and user_watchlist_active:
        clean_wl = set([t.upper().replace("$", "").strip() for t in user_watchlist_active])
        filtered_items = [
            s for s in filtered_items 
            if clean_wl.intersection([market_data.clean_ticker_symbol(a) for a in (s.get("activos_ganadores", []) + s.get("activos_perdedores", []) + s.get("activos_afectados", []))])
        ]

    if not filtered_items:
        st.info("No se encontraron publicaciones con los filtros aplicados.")
    else:
        st.caption(f"Mostrando {len(filtered_items)} publicaciones ordenadas de más a menos reciente.")
        for index, item in enumerate(filtered_items):
            rec = item.get("recomendacion", "Sin interés")
            is_buy = (rec == "Invertir")
            is_sell = ("No invertir" in rec or "Vender" in rec)

            badge_label = "🟢 COMPRAR / ALCISTA" if is_buy else ("🔴 NO INVERTIR / BAJISTA" if is_sell else "⚪ SIN IMPACTO FINANCIERO")
            badge_color = "#10b981" if is_buy else ("#f43f5e" if is_sell else "#94a3b8")
            
            with st.expander(f"{badge_label} · {item.get('autor', 'Fuente')} · {item.get('fecha', '')}", expanded=(index < 2)):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.html(f"""
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
                        <span style="background:{badge_color}22; color:{badge_color}; border:1px solid {badge_color}55; padding:2px 8px; border-radius:5px; font-weight:700; font-size:0.8rem;">
                            {badge_label}
                        </span>
                        <strong style="color:#f8fafc;">{html.escape(item.get('autor', ''))}</strong>
                        <span style="color:#94a3b8; font-size:0.85rem;">({html.escape(item.get('plataforma', ''))})</span>
                    </div>
                    """)
                with c2:
                    st.caption(f"📅 {item.get('fecha')}")

                if item.get("url"):
                    st.link_button("Abrir fuente original ↗", item["url"], width="content")

                st.caption("📌 Texto Completo:")
                render_quote_text(item.get("texto"))

                activos = item.get("activos_afectados", [])
                if activos:
                    render_asset_badges(activos)

                tesis_text = item.get("tesis_inversion") or item.get("justificacion")
                render_thesis_text(tesis_text)

# ================= TAB 5: SINCRONIZACIÓN EN VIVO =================
with tab_scan:
    st.subheader("🔄 Centro de Control y Sincronización")
    st.markdown("Consulta y extrae declaraciones de todos los endpoints y fuentes RSS configuradas.")

    col_sc1, col_sc2 = st.columns([2, 3])
    with col_sc1:
        if st.button("🚀 Forzar Sincronización Global Ahora", type="primary", use_container_width=True):
            with st.spinner("Conectando con fuentes y analizando noticias con IA..."):
                count, err = execute_feed_scan()
                if err:
                    st.error(err)
                else:
                    st.success(f"¡Sincronización completada! Se han procesado {count} nuevas noticias.")
                    st.rerun()

    with col_sc2:
        current_status = monitor_service.get_monitor_status()
        state = "en ejecución" if current_status["running"] else "iniciándose"
        st.info(f"🟢 **Monitor continuo {state}:** frecuencia cada **{current_status['interval_minutes']} min** · Última sincronización: **{format_sync_time(current_status['last_sync'])}**")

    st.markdown("---")
    st.subheader("🦅 Monitorización Específica: Donald Trump (Truth Social API)")
    st.caption("Acceso directo a la API pública de Truth Social de @realDonaldTrump con sanitización de reposts vacíos.")

    col_tr1, col_tr2 = st.columns([2, 3])
    with col_tr1:
        if st.button("🦅 Sincronizar Truth Social de Trump", type="secondary", use_container_width=True):
            if not st.session_state.api_key:
                st.error("Configura tu GROQ_API_KEY en la barra lateral.")
            else:
                with st.spinner("Descargando declaraciones recientes de Donald Trump en Truth Social..."):
                    trump_posts = data_fetcher.fetch_trump_truth_social_posts(max_posts=30)
                    new_trump = [p for p in trump_posts if not db.post_exists(p["id"])]
                    added = 0
                    for post in new_trump:
                        try:
                            res = analyzer.analyze_political_post(
                                author=post["autor"],
                                platform=post["plataforma"],
                                text=post["texto"],
                                api_key=st.session_state.api_key,
                                model=st.session_state.selected_model
                            )
                            db.save_analysis(post, res)
                            added += 1
                        except Exception as e:
                            print(f"Error procesando Truth Social: {e}")
                    
                    if added > 0:
                        st.success(f"¡Sincronizado! {added} nuevas declaraciones analizadas.")
                    else:
                        st.info("Todas las declaraciones recientes de Trump ya están al día en la base de datos.")
                    st.rerun()

    with col_tr2:
        st.caption("ℹ️ El monitor continuo en segundo plano ya incluye Truth Social en cada ciclo.")

    st.markdown("---")
    st.subheader("🎯 Sincronización Manual por Canal Específico")
    st.caption("Fuerza la consulta inmediata de un canal en particular para comprobar si ha publicado nuevas resoluciones:")
    
    col_sel1, col_sel2 = st.columns([3, 2])
    with col_sel1:
        source_options = [s["autor"] for s in config.MONITORED_SOURCES]
        target_source_name = st.selectbox("Selecciona Canal a Consultar", options=source_options)
    with col_sel2:
        st.write("")
        st.write("")
        if st.button("⚡ Sincronizar Canal Seleccionado", type="primary", use_container_width=True):
            if not st.session_state.api_key:
                st.error("Configura tu GROQ_API_KEY en la barra lateral.")
            else:
                chosen_source = next(s for s in config.MONITORED_SOURCES if s["autor"] == target_source_name)
                with st.spinner(f"Consultando {target_source_name}..."):
                    if chosen_source.get("id") == "truth_social_trump_rss":
                        items = data_fetcher.fetch_trump_truth_social_posts(max_posts=30)
                    else:
                        items = data_fetcher.fetch_single_rss_source(chosen_source)
                    
                    new_items = [p for p in items if not db.post_exists(p["id"])]
                    added = 0
                    for p in new_items:
                        try:
                            res = analyzer.analyze_political_post(
                                author=p["autor"],
                                platform=p["plataforma"],
                                text=p["texto"],
                                api_key=st.session_state.api_key,
                                model=st.session_state.selected_model
                            )
                            if db.save_analysis(p, res):
                                added += 1
                        except Exception:
                            pass
                    
                    if added > 0:
                        st.success(f"¡Sincronizado! {added} nuevas publicaciones de {target_source_name} procesadas.")
                    else:
                        st.info(f"El canal {target_source_name} ya está al día en la base de datos.")
                    st.rerun()

    st.markdown("---")
    st.subheader("🔔 Notificaciones & Webhooks en Vivo (Discord / Slack / Telegram)")
    st.caption("Recibe una alerta instantánea cada vez que el monitor detecte una señal de COMPRA o VENTA con impacto ALTO:")

    current_webhook = db.get_setting("webhook_url", "")
    col_w1, col_w2 = st.columns([3, 1])
    with col_w1:
        wh_input = st.text_input("Webhook URL (Discord, Slack, Make o n8n)", value=current_webhook, placeholder="https://discord.com/api/webhooks/...")
    with col_w2:
        st.write("")
        st.write("")
        if st.button("💾 Guardar Webhook", use_container_width=True):
            db.set_setting("webhook_url", wh_input.strip())
            st.toast("URL de Webhook guardada exitosamente", icon="🔔")
            st.rerun()

    if current_webhook:
        if st.button("🧪 Enviar Alerta de Prueba al Webhook", type="secondary"):
            test_post = {
                "autor": "PolitiSignal Terminal",
                "plataforma": "Sistema de Alertas",
                "texto": "Test de conectividad con el Webhook institucional de PolitiSignal AI.",
                "url": "http://192.168.1.66:8501/"
            }
            test_analysis = {
                "nivel_relevancia": "Alta",
                "recomendacion": "Invertir",
                "tesis_inversion": "Prueba de conectividad exitosa: las señales de alto impacto llegarán a este canal en tiempo real.",
                "activos_ganadores": ["$NVDA", "$TSLA"],
                "activos_perdedores": ["$SPY"]
            }
            monitor_service.dispatch_webhook_alert(test_post, test_analysis)
            st.success("¡Alerta de prueba enviada con éxito al Webhook!")

# ================= TAB 6: ANALIZADOR A DEMANDA =================
with tab_manual:
    st.subheader("✍️ Analizador a Demanda")
    st.markdown("Pega cualquier declaración política, tuit o rueda de prensa para extraer al instante su tesis de inversión y tickers recomendados:")

    col_m1, col_m2 = st.columns(2)
    with col_m1:
        man_author = st.text_input("Autor / Líder Político", value="Donald Trump")
    with col_m2:
        man_platform = st.text_input("Plataforma / Fuente", value="Rueda de Prensa / Declaraciones")

    man_text = st.text_area(
        "Texto de la Declaración",
        height=130,
        placeholder="Ej: Vamos a aplicar un arancel del 25% sobre todo el acero y aluminio importado, y otorgaremos exenciones fiscales masivas a fabricantes domésticos..."
    )

    if st.button("🚀 Evaluar Impacto y Extraer Tesis", type="primary"):
        if not st.session_state.api_key:
            st.error("Introduce tu GROQ_API_KEY en la barra lateral.")
        elif not man_text.strip():
            st.warning("Introduce un texto para analizar.")
        else:
            with st.spinner("Evaluando implicaciones macroeconómicas con IA..."):
                try:
                    res = analyzer.analyze_political_post(
                        author=man_author,
                        platform=man_platform,
                        text=man_text,
                        api_key=st.session_state.api_key,
                        model=st.session_state.selected_model
                    )

                    st.success("¡Análisis completado con éxito!")
                    
                    with st.container(border=True):
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.metric("Recomendación", res.get("recomendacion", "N/A"))
                        with c2:
                            st.metric("Orden Trading", res.get("accion_inversion", "N/A"))
                        with c3:
                            st.metric("Nivel Impacto", res.get("nivel_relevancia", "N/A"))

                        st.markdown("#### 💡 Tesis de Inversión:")
                        render_thesis_text(res.get("tesis_inversion") or res.get("justificacion"))

                        col_act1, col_act2 = st.columns(2)
                        with col_act1:
                            st.markdown("##### 🟢 Empresas / Tickers a COMPRAR:")
                            render_buy_badges_with_quotes(res.get("activos_ganadores"), live_market_quotes)
                        with col_act2:
                            st.markdown("##### 🔴 Empresas / Tickers a VENDER / EVITAR:")
                            render_sell_badges_with_quotes(res.get("activos_perdedores"), live_market_quotes)

                    # Guardar automáticamente en BD
                    post_id = data_fetcher.generate_post_id(man_author, man_text)
                    post_obj = {
                        "id": post_id,
                        "autor": man_author,
                        "plataforma": man_platform,
                        "texto": man_text,
                        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "url": "https://analisis-directo.local"
                    }
                    if not db.post_exists(post_id):
                        db.save_analysis(post_obj, res)
                        st.toast("Análisis guardado en la base de datos", icon="💾")

                except Exception as e:
                    st.error(f"Error durante el análisis: {e}")

# ================= TAB 7: FUENTES MONITOREADAS =================
with tab_sources:
    st.subheader("📋 Red de Inteligencia Macroeconómica Global en Producción")
    st.caption(f"{len(config.MONITORED_SOURCES)} canales oficiales e institucionales de ingesta continua multihilo monitorizados 24/7.")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Canales Activos", f"{len(config.MONITORED_SOURCES)} Fuentes", "100% Cobertura Global")
    with k2:
        st.metric("Bancos Centrales", "Fed · BCE · BoE · BoJ", "USD · EUR · GBP · JPY")
    with k3:
        st.metric("Reguladores & Mercados", "SEC · CFTC · UE", "Acciones & Futuros")
    with k4:
        st.metric("Radars Sectoriales", "Chips · OPEP · Defensa", "Materias Primas & Geopolítica")

    st.markdown("---")

    sources_df = pd.DataFrame([
        {
            "Icono": s.get("avatar", "📰"),
            "Líder / Entidad": s["autor"],
            "Plataforma": s["plataforma"],
            "Categoría": s["categoria"],
            "Canal": "API Pública Directa" if s.get("id") == "truth_social_trump_rss" else s["url"],
            "Estado": "🟢 API Directa" if s.get("id") == "truth_social_trump_rss" else ("🟢 Activo (200 OK)" if s.get("activo") else "🔴 Inactivo")
        }
        for s in config.MONITORED_SOURCES
    ])
    st.dataframe(
        sources_df,
        column_config={
            "Icono": st.column_config.TextColumn("", width="small"),
            "Líder / Entidad": st.column_config.TextColumn("Fuente / Emisor", width="medium"),
            "Plataforma": st.column_config.TextColumn("Medio", width="medium"),
            "Categoría": st.column_config.TextColumn("Categoría Macroeconómica", width="medium"),
            "Canal": st.column_config.TextColumn("Endpoint", width="large"),
            "Estado": st.column_config.TextColumn("Estado", width="small")
        },
        use_container_width=True,
        hide_index=True
    )
