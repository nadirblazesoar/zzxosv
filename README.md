> 📡 **free trading signals — daily picks** · [open →](https://194-242-56-10.sslip.io/m/gh)

# 🏛️ PolitiSignal AI · Institutional Financial Terminal & Macro Intelligence

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B.svg)](https://streamlit.io/)
[![Groq](https://img.shields.io/badge/Groq-Ultra--Fast%20Inference-f55036.svg)](https://groq.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**PolitiSignal AI** is a quantitative macroeconomic intelligence and trading-radar platform that monitors official policy statements, central bank decisions, and global regulations in real time.

Using ultra-fast inference with the **Groq SDK** and latest-generation models with automatic failover (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`), the system quantifies the financial impact of every event, extracting fundamental theses, sentiment bias (`-100` to `+100` pts), and direct buy and sell orders for equities, indices, currencies, and commodities.

---

## ✨ Key Features

### 🌐 1. Macroeconomic Intelligence Network (18 Global Channels)
Continuous multithreaded monitoring with SHA-256 cryptographic deduplication:
- **Central Banks (G4):** Federal Reserve (USD), European Central Bank (EUR), Bank of England (GBP), Bank of Japan (JPY).
- **Market Regulators:** SEC (Wall Street / Equities), CFTC (Commodities / Futures), European Commission (Press Corner).
- **Direct Presidential Statements:** Donald Trump (Truth Social Public API), Pedro Sánchez (La Moncloa).
- **Geopolitics & Trade War:** Financial Times World, Global Tariff Radar, Latam & Mercosur Radar, Germany & European Engine Radar.
- **Strategic Verticals:** Semiconductor & Chip Radar (Nvidia, TSMC, ASML), OPEC & Brent Oil Radar, Military Defense & NATO Budgets Radar, Cryptoassets & Bitcoin ETF Regulation Radar.

### 📈 2. Financial Terminal and Institutional-Grade UI
- **Live Financial Ticker Tape:** Animated top bar with real-time stock quotes from Yahoo Finance and intelligent caching.
- **Political Sentiment Thermometer:** Plotly quantitative gauge (`-100` to `+100` pts) that measures risk appetite vs. risk aversion.
- **Sentiment Evolution Over Time:** Daily historical chart of bullish, bearish, and neutral signals.
- **Political Pressure Balance by Asset:** Stacked bar chart that breaks down buys vs. sells for the 12 tickers most impacted by policy.
- **Macro Flash of the Day (Hedge Fund Memo):** Automatic AI generation of the morning investment memo with Markdown (`.md`) download.

### 💼 3. Custom Watchlist & Portfolio Stress Tester
- Configure your own stock portfolio (`$NVDA`, `$TSLA`, `$AAPL`, `$SAN.MC`, etc.).
- Interactive sidebar filter: **"Filter only my Watchlist"** to isolate geopolitical impact on your investments.
- **Exposure Scanner & Stress Tester:** Enter any asset or currency and evaluate its historical net political bias, identified key catalysts, and related official events.

### 🔔 4. Live Webhook Alerts (Discord / Slack / Telegram)
- Automatic dispatch of real-time push notifications when the engine detects a **High Relevance** signal with a **BUY** or **SELL** recommendation.
- Compatible con Discord, Slack, Make, n8n o bots de Telegram.

### ⚡ 5. Arquitectura de Alta Disponibilidad & Docker Ready
- **SQLite en Modo WAL:** Concurrencia real sin bloqueos de lectura/escritura (`PRAGMA journal_mode=WAL;`).
- **Failover Automático de Modelos:** Conmutación sin interrupciones entre modelos Groq ante límites de cuota (TPM).
- **Monitor Autónomo en Segundo Plano:** Proceso desacoplado que opera 24/7 de forma continua independientemente del navegador.
- **Exportación Dual:** Descarga completa de datos tanto en CSV como en JSON estructurado.

---

## 📁 Estructura del Proyecto

```text
politisignal-ai/
├── app.py                   # Terminal interactivo Streamlit con estilo Bloomberg/Terminal
├── config.py                # Red de 18 fuentes oficiales y configuración de modelos
├── analyzer.py              # Motor de inferencia IA con Groq, failover y control de TPM
├── data_fetcher.py          # Ingesta multihilo concurrente de RSS y API de Truth Social
├── database.py              # Esquema SQLite WAL, queries unificadas y stress tester
├── market_data.py           # Conector de cotizaciones bursátiles en tiempo real (Yahoo Finance)
├── monitor_service.py       # Lógica compartida de sincronización y alertas webhook
├── monitor_worker.py        # Proceso demonio en segundo plano 24/7
├── docker-compose.yml       # Orquestación de contenedores Docker
├── Dockerfile               # Imagen optimizada en Python 3.11 Slim
├── requirements.txt         # Dependencias de producción
├── .env.example             # Plantilla de variables de entorno
└── README.md                # Documentación técnica
```

---

## 🚀 Despliegue Rápido con Docker

La forma recomendada de desplegar PolitiSignal AI es mediante Docker Compose:

```bash
# 1. Clonar el repositorio
git clone https://github.com/angelrb95/politisignal-ai.git
cd politisignal-ai

# 2. Configurar variables de entorno
cp .env.example .env
# Añade tu GROQ_API_KEY en .env

# 3. Levantar con Docker Compose
docker compose up -d --build
```

Accede al terminal abriendo en tu navegador: **`http://localhost:8501`**.

---

## 💻 Instalación Local (Sin Docker)

```bash
# 1. Crear entorno virtual
python -m venv .venv
source .venv/bin/activate   # En Linux/Mac
# .venv\Scripts\activate    # En Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar .env
cp .env.example .env

# 4. Iniciar Streamlit
streamlit run app.py
```

---

## 🛠️ Stack Tecnológico

- **Frontend & Dashboard:** [Streamlit](https://streamlit.io/), [Plotly](https://plotly.com/)
- **Inferencia LLM:** [Groq Cloud](https://groq.com/) (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `groq/compound`)
- **Datos Bursátiles:** [Yahoo Finance Charts API](https://finance.yahoo.com/)
- **Base de Datos:** [SQLite 3](https://sqlite.org/) con WAL (Write-Ahead Logging)
- **Ingesta:** `feedparser`, `requests`, `BeautifulSoup4`
- **Contenedores:** [Docker](https://www.docker.com/) & Docker Compose

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.


---

### 📡 Follow

free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
