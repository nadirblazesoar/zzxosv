# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
# Clave de API de Groq y Modelo
import os
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
DB_PATH: str = os.getenv("DB_PATH", "posts.db")
DEFAULT_AUTO_REFRESH_MINUTES: int = 5

MONITORED_SOURCES: List[Dict[str, Any]] = [
    {
        "id": "fed_press_releases",
        "autor": "Federal Reserve (Jerome Powell)",
        "plataforma": "Federal Reserve RSS",
        "url": "https://www.federalreserve.gov/feeds/press_all.xml",
        "categoria": "Política Monetaria / Tipos de Interés USD",
        "activo": True,
        "avatar": "💵"
    },
    {
        "id": "ecb_press",
        "autor": "Banco Central Europeo (BCE)",
        "plataforma": "ECB Press Releases",
        "url": "https://www.ecb.europa.eu/rss/press.html",
        "categoria": "Política Monetaria Europea (EUR)",
        "activo": True,
        "avatar": "💶"
    },
    {
        "id": "boe_press",
        "autor": "Bank of England (BoE)",
        "plataforma": "Bank of England News",
        "url": "https://www.bankofengland.co.uk/rss/news",
        "categoria": "Política Monetaria / Tipos de Interés GBP",
        "activo": True,
        "avatar": "🇬🇧"
    },
    {
        "id": "boj_press",
        "autor": "Bank of Japan (Banco de Japón)",
        "plataforma": "BoJ Press Releases",
        "url": "https://www.boj.or.jp/en/rss/whatsnew.xml",
        "categoria": "Asia & Política Monetaria JPY",
        "activo": True,
        "avatar": "🇯🇵"
    },
    {
        "id": "sec_press_releases",
        "autor": "Securities and Exchange Commission (SEC)",
        "plataforma": "SEC Press Releases",
        "url": "https://www.sec.gov/news/pressreleases.rss",
        "categoria": "EE. UU. / Mercados & Regulación Financiera",
        "activo": True,
        "avatar": "🏛️"
    },
    {
        "id": "cftc_commodities",
        "autor": "CFTC (Derivados & Commodities)",
        "plataforma": "CFTC Press Releases",
        "url": "https://www.cftc.gov/PressRoom/PressReleases/rss.xml",
        "categoria": "Materias Primas & Futuros Financieros",
        "activo": True,
        "avatar": "🌾"
    },
    {
        "id": "ec_press_corner",
        "autor": "Comisión Europea (Press Corner)",
        "plataforma": "European Commission",
        "url": "https://ec.europa.eu/commission/presscorner/api/rss?language=es",
        "categoria": "Unión Europea / Comercio & Regulación",
        "activo": True,
        "avatar": "🇪🇺"
    },
    {
        "id": "truth_social_trump_rss",
        "autor": "Donald Trump",
        "plataforma": "Truth Social",
        "url": "https://truthsocial.com/users/realDonaldTrump/rss",
        "categoria": "EE. UU. / Declaraciones Directas Presidenciales",
        "activo": True,
        "avatar": "🦅"
    },
    {
        "id": "moncloa_sanchez",
        "autor": "Pedro Sánchez (Gobierno de España)",
        "plataforma": "La Moncloa / Prensa",
        "url": "https://www.lamoncloa.gob.es/rss/notasprensa.aspx",
        "categoria": "España / Fiscal & Política Nacional",
        "activo": True,
        "avatar": "🇪🇸"
    },
    {
        "id": "ft_geopolitics",
        "autor": "Financial Times",
        "plataforma": "FT Geopolitics & World",
        "url": "https://www.ft.com/world?format=rss",
        "categoria": "Geopolítica & Comercio Internacional",
        "activo": True,
        "avatar": "🌐"
    },
    {
        "id": "tariffs_trade_war",
        "autor": "Radar de Aranceles y Comercio",
        "plataforma": "Global Trade & Tariffs Feed",
        "url": "https://news.google.com/rss/search?q=tariffs+sanctions+trade+war+economy&hl=en-US&gl=US&ceid=US:en",
        "categoria": "Aranceles, Sanciones & Guerra Comercial",
        "activo": True,
        "avatar": "⚔️"
    },
    {
        "id": "spain_fiscal_economy",
        "autor": "Economía & Política Fiscal España",
        "plataforma": "Boletín Económico España / UE",
        "url": "https://news.google.com/rss/search?q=Gobierno+Espana+aranceles+impuestos+economia&hl=es&gl=ES&ceid=ES:es",
        "categoria": "España / Política Fiscal & Aranceles",
        "activo": True,
        "avatar": "📊"
    },
    {
        "id": "semiconductors_chips",
        "autor": "Radar Semiconductores & Chips Tech",
        "plataforma": "Tech Supply Chain Intel",
        "url": "https://news.google.com/rss/search?q=semiconductores+chips+TSMC+Nvidia+ASML+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Tecnología, Chips & Geopolítica",
        "activo": True,
        "avatar": "💾"
    },
    {
        "id": "opec_energy_oil",
        "autor": "Radar OPEP & Energía Global",
        "plataforma": "Global Energy & Oil Intel",
        "url": "https://news.google.com/rss/search?q=OPEP+petroleo+brent+crudo+gas+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Energía, Petróleo Brent & Gas",
        "activo": True,
        "avatar": "🛢️"
    },
    {
        "id": "defense_military",
        "autor": "Radar Defensa & Industria Militar",
        "plataforma": "Defense & NATO Intel",
        "url": "https://news.google.com/rss/search?q=gasto+militar+defensa+presupuesto+OTAN+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Defensa, Gasto Militar & OTAN",
        "activo": True,
        "avatar": "🛡️"
    },
    {
        "id": "crypto_regulation",
        "autor": "Radar Criptoactivos & Regulación",
        "plataforma": "Crypto & Digital Assets Intel",
        "url": "https://news.google.com/rss/search?q=regulacion+criptomonedas+bitcoin+sec+etf+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Criptoactivos, Blockchain & Regulación",
        "activo": True,
        "avatar": "⚡"
    },
    {
        "id": "germany_bundesbank",
        "autor": "Radar Alemania & Motor Europeo",
        "plataforma": "German & Eurozone Industry Intel",
        "url": "https://news.google.com/rss/search?q=Alemania+recesion+Bundesbank+economia+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Alemania, Bundesbank & Industria UE",
        "activo": True,
        "avatar": "🇩🇪"
    },
    {
        "id": "latam_trade",
        "autor": "Radar Latam & Comercio Emergente",
        "plataforma": "Emerging Markets & Latam Intel",
        "url": "https://news.google.com/rss/search?q=aranceles+Mexico+Brasil+comercio+when:7d&hl=es&gl=ES&ceid=ES:es",
        "categoria": "Latinoamérica, Mercosur & Aranceles",
        "activo": True,
        "avatar": "🌎"
    }
]

REQUEST_TIMEOUT_SECONDS: int = 12
MAX_WORKERS: int = 10
