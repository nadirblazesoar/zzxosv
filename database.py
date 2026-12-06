# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""
Módulo de Base de Datos SQLite para Political Sentiment Analyzer.
Maneja el almacenamiento persistente, control de duplicados, consultas con filtros y resúmenes ejecutivos
ordenados estrictamente por la FECHA REAL DE PUBLICACIÓN de más reciente a más antigua.
"""

import sqlite3
import json
import re
import time
from typing import List, Dict, Any, Optional
import dateutil.parser
import os
from config import DB_PATH

def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Crea y devuelve una conexión a la base de datos SQLite con modo WAL de alto rendimiento."""
    conn = sqlite3.connect(db_path, check_same_thread=False, timeout=20.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.row_factory = sqlite3.Row
    return conn

def normalize_date_str(date_input: Any) -> str:
    """Normaliza cualquier fecha a formato ISO YYYY-MM-DD HH:MM:SS."""
    if not date_input:
        return time.strftime("%Y-%m-%d %H:%M:%S")
    if hasattr(date_input, "tm_year") or isinstance(date_input, (time.struct_time, tuple)):
        try:
            return time.strftime("%Y-%m-%d %H:%M:%S", date_input)
        except Exception:
            pass
    if isinstance(date_input, str):
        try:
            dt = dateutil.parser.parse(date_input)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass
    return time.strftime("%Y-%m-%d %H:%M:%S")

def init_db(db_path: str = DB_PATH) -> None:
    """Inicializa la base de datos creando tablas e índices si no existen."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analisis (
            id TEXT PRIMARY KEY,
            autor TEXT NOT NULL,
            plataforma TEXT NOT NULL,
            texto TEXT NOT NULL,
            fecha TEXT NOT NULL,
            url TEXT,
            interes_financiero INTEGER NOT NULL,
            sentimiento TEXT NOT NULL,
            activos_afectados TEXT NOT NULL,
            nivel_relevancia TEXT NOT NULL,
            recomendacion TEXT NOT NULL,
            justificacion TEXT NOT NULL,
            raw_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuracion (
            clave TEXT PRIMARY KEY,
            valor TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlist (
            ticker TEXT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS macro_briefing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analisis_fecha ON analisis(fecha DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analisis_created ON analisis(created_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analisis_autor ON analisis(autor)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analisis_recomendacion ON analisis(recomendacion)")
    
    # Migración/Normalización automática de fechas antiguas si existen
    cursor.execute("SELECT id, fecha FROM analisis")
    rows = cursor.fetchall()
    for r in rows:
        raw_f = r["fecha"]
        norm_f = normalize_date_str(raw_f)
        if norm_f != raw_f:
            cursor.execute("UPDATE analisis SET fecha = ? WHERE id = ?", (norm_f, r["id"]))
            
    conn.commit()
    conn.close()

def get_setting(clave: str, default: Any = None, db_path: str = DB_PATH) -> Any:
    """Recupera un ajuste guardado de forma persistente."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT valor FROM configuracion WHERE clave = ? LIMIT 1", (clave,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return row["valor"]
    return default

def set_setting(clave: str, valor: Any, db_path: str = DB_PATH) -> None:
    """Guarda un ajuste de forma persistente para que perdure tras recargar la página."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO configuracion (clave, valor, updated_at) 
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor, updated_at = CURRENT_TIMESTAMP
    """, (clave, str(valor)))
    conn.commit()
    conn.close()

def clean_item_list(items: Any) -> List[str]:
    """Limpia etiquetas HTML residuales o texto sucio de listas de tickers y empresas."""
    if not items:
        return []
    if isinstance(items, str):
        items = re.split(r"[,;\n]+", items)
    cleaned = []
    for item in items:
        text = re.sub(r"<[^>]+>", "", str(item)).strip()
        text = text.replace("`", "").replace("'", "").replace('"', "").replace("[", "").replace("]", "").strip()
        if text and len(text) > 1 and text.lower() not in ["none", "null", "n/a", "undefined"]:
            subparts = [p.strip() for p in re.split(r"[,;]+", text) if p.strip()]
            cleaned.extend(subparts)
    return list(dict.fromkeys(cleaned))

def post_exists(post_id: str, db_path: str = DB_PATH) -> bool:
    """Comprueba si un post con el ID especificado ya ha sido analizado y guardado."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM analisis WHERE id = ? LIMIT 1", (post_id,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def save_analysis(post: Dict[str, Any], analysis: Dict[str, Any], db_path: str = DB_PATH) -> bool:
    """
    Guarda un nuevo post analizado en la base de datos con fecha de publicación normalizada.
    """
    if post_exists(post["id"], db_path):
        return False

    conn = get_connection(db_path)
    cursor = conn.cursor()

    activos = clean_item_list(analysis.get("activos_afectados", []))
    activos_str = json.dumps(activos, ensure_ascii=False)

    cleaned_analysis = dict(analysis)
    cleaned_analysis["activos_ganadores"] = clean_item_list(analysis.get("activos_ganadores", []))
    cleaned_analysis["activos_perdedores"] = clean_item_list(analysis.get("activos_perdedores", []))
    cleaned_analysis["activos_afectados"] = activos

    fecha_normalizada = normalize_date_str(post.get("fecha"))

    cursor.execute("""
        INSERT OR IGNORE INTO analisis (
            id, autor, plataforma, texto, fecha, url,
            interes_financiero, sentimiento, activos_afectados,
            nivel_relevancia, recomendacion, justificacion, raw_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (
        post.get("id"),
        post.get("autor", "Desconocido"),
        post.get("plataforma", "Desconocida"),
        post.get("texto", ""),
        fecha_normalizada,
        post.get("url", ""),
        1 if analysis.get("interes_financiero") else 0,
        analysis.get("sentimiento", "Neutro"),
        activos_str,
        analysis.get("nivel_relevancia", "Media"),
        analysis.get("recomendacion", "Sin interés"),
        analysis.get("justificacion", ""),
        json.dumps(cleaned_analysis, ensure_ascii=False)
    ))

    conn.commit()
    conn.close()
    return True

def get_all_analyses(
    limit: int = 200,
    autor: Optional[str] = None,
    recomendacion: Optional[str] = None,
    nivel_relevancia: Optional[str] = None,
    sentimiento: Optional[str] = None,
    busqueda: Optional[str] = None,
    db_path: str = DB_PATH
) -> List[Dict[str, Any]]:
    """
    Recupera los análisis ordenados estrictamente por la FECHA DE PUBLICACIÓN (fecha DESC) de más reciente a más vieja.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    query = "SELECT * FROM analisis WHERE 1=1"
    params = []

    if autor and autor != "Todos":
        query += " AND autor = ?"
        params.append(autor)

    if recomendacion and recomendacion != "Todas":
        query += " AND recomendacion = ?"
        params.append(recomendacion)

    if nivel_relevancia and nivel_relevancia != "Todas":
        query += " AND nivel_relevancia = ?"
        params.append(nivel_relevancia)

    if sentimiento and sentimiento != "Todos":
        query += " AND sentimiento = ?"
        params.append(sentimiento)

    if busqueda:
        query += " AND (texto LIKE ? OR justificacion LIKE ? OR activos_afectados LIKE ? OR raw_json LIKE ?)"
        term = f"%{busqueda}%"
        params.extend([term, term, term, term])

    # Ordenación cronológica exacta por fecha de publicación real (aprovechando el índice B-tree nativo)
    query += " ORDER BY fecha DESC, created_at DESC, rowid DESC LIMIT ?"
    params.append(limit)

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        item = dict(r)
        raw_data = {}
        if item.get("raw_json"):
            try:
                raw_data = json.loads(item["raw_json"])
            except Exception:
                raw_data = {}

        item["tesis_inversion"] = raw_data.get("tesis_inversion", item.get("justificacion", ""))
        item["accion_inversion"] = raw_data.get("accion_inversion", "COMPRAR / LARGOS" if item.get("recomendacion") == "Invertir" else ("VENDER / CORTOS" if "No invertir" in item.get("recomendacion", "") else "SIN ACCIÓN"))
        item["activos_ganadores"] = clean_item_list(raw_data.get("activos_ganadores", []))
        item["activos_perdedores"] = clean_item_list(raw_data.get("activos_perdedores", []))

        try:
            item["activos_afectados"] = clean_item_list(json.loads(item["activos_afectados"]))
        except Exception:
            item["activos_afectados"] = clean_item_list([item["activos_afectados"]])
            
        item["interes_financiero"] = bool(item["interes_financiero"])
        results.append(item)

    return results

def get_investment_opportunities(limit: int = 50, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Obtiene publicaciones con señales claras de compra/venta ordenadas por fecha de publicación más reciente."""
    search_limit = max(500, limit * 6)
    all_data = get_all_analyses(limit=search_limit, db_path=db_path)
    signals = [
        d for d in all_data 
        if d.get("recomendacion") in ["Invertir", "No invertir / Vender"] 
        or (d.get("activos_ganadores") and len(d.get("activos_ganadores")) > 0)
        or (d.get("activos_perdedores") and len(d.get("activos_perdedores")) > 0)
    ]
    return signals[:limit]

def get_company_summaries(limit: int = 100, db_path: str = DB_PATH) -> Dict[str, List[Dict[str, Any]]]:
    """
    Agrupa y extrae un resumen consolidado de empresas y activos específicos para COMPRAR y para VENDER
    ordenados por fecha de publicación más reciente.
    """
    all_signals = get_investment_opportunities(limit=limit, db_path=db_path)
    
    compras: List[Dict[str, Any]] = []
    ventas: List[Dict[str, Any]] = []
    
    seen_buy_tickers = set()
    seen_sell_tickers = set()

    for s in all_signals:
        autor = s.get("autor", "Líder Político")
        fecha = s.get("fecha", "")
        tesis = s.get("tesis_inversion") or s.get("justificacion")
        relevancia = s.get("nivel_relevancia", "Media")
        
        # Ganadores (Compras)
        for ticker in s.get("activos_ganadores", []):
            if ticker not in seen_buy_tickers:
                seen_buy_tickers.add(ticker)
                compras.append({
                    "Fecha Publicación": fecha,
                    "Empresa / Ticker": ticker,
                    "Acción": "🟢 COMPRAR",
                    "Impulsor Político": autor,
                    "Tesis / Catalizador": tesis[:160] + "..." if len(tesis) > 160 else tesis,
                    "Impacto": relevancia
                })
                
        # Perdedores (Ventas / Evitar)
        for ticker in s.get("activos_perdedores", []):
            if ticker not in seen_sell_tickers:
                seen_sell_tickers.add(ticker)
                ventas.append({
                    "Fecha Publicación": fecha,
                    "Empresa / Ticker": ticker,
                    "Acción": "🔴 VENDER / EVITAR",
                    "Impulsor Político": autor,
                    "Riesgo / Motivo": tesis[:160] + "..." if len(tesis) > 160 else tesis,
                    "Impacto": relevancia
                })

    return {
        "compras": compras,
        "ventas": ventas
    }

def get_metrics(db_path: str = DB_PATH) -> Dict[str, Any]:
    """Calcula estadísticas agregadas en una única consulta optimizada."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            COUNT(*),
            COALESCE(SUM(CASE WHEN recomendacion = 'Invertir' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN recomendacion LIKE 'No invertir%' OR recomendacion LIKE '%Vender%' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN recomendacion = 'Sin interés' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN nivel_relevancia = 'Alta' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN sentimiento = 'Alcista' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN sentimiento = 'Bajista' THEN 1 ELSE 0 END), 0)
        FROM analisis
    """)
    row = cursor.fetchone()
    conn.close()

    return {
        "total_posts": int(row[0] or 0),
        "total_invertir": int(row[1] or 0),
        "total_no_invertir": int(row[2] or 0),
        "total_sin_interes": int(row[3] or 0),
        "total_alta_relevancia": int(row[4] or 0),
        "total_alcistas": int(row[5] or 0),
        "total_bajistas": int(row[6] or 0)
    }

def get_distinct_authors(db_path: str = DB_PATH) -> List[str]:
    """Obtiene la lista única de autores registrados."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT autor FROM analisis ORDER BY autor ASC")
    rows = cursor.fetchall()
    conn.close()
    return [r[0] for r in rows]

def clear_all(db_path: str = DB_PATH) -> None:
    """Elimina todos los registros de análisis."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM analisis")
    conn.commit()
    conn.close()

# ----------------- WATCHLIST PERSONALIZADA -----------------

def get_watchlist(db_path: str = DB_PATH) -> List[str]:
    """Recupera la lista de tickers guardados en la Watchlist del usuario."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT ticker FROM watchlist ORDER BY ticker ASC")
    rows = cursor.fetchall()
    conn.close()
    return [r["ticker"] for r in rows]

def add_to_watchlist(ticker: str, db_path: str = DB_PATH) -> bool:
    """Añade un ticker a la Watchlist personal."""
    clean = ticker.strip().upper()
    if not clean:
        return False
    if not clean.startswith("$"):
        clean = f"${clean}"
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO watchlist (ticker) VALUES (?)", (clean,))
    changed = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return changed

def remove_from_watchlist(ticker: str, db_path: str = DB_PATH) -> bool:
    """Elimina un ticker de la Watchlist."""
    clean = ticker.strip().upper()
    if not clean.startswith("$"):
        clean = f"${clean}"
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM watchlist WHERE ticker = ?", (clean,))
    changed = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return changed

def get_watchlist_signals(watchlist_tickers: List[str], limit: int = 50, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Filtra y devuelve señales que afecten específicamente a los activos de la Watchlist."""
    if not watchlist_tickers:
        return []
    all_data = get_all_analyses(limit=600, db_path=db_path)
    matched = []
    clean_targets = set([t.upper().replace("$", "").strip() for t in watchlist_tickers])
    
    for item in all_data:
        mentioned = [
            str(a).upper().replace("$", "").strip()
            for a in (item.get("activos_ganadores", []) + item.get("activos_perdedores", []) + item.get("activos_afectados", []))
        ]
        if clean_targets.intersection(mentioned):
            matched.append(item)
            
    return matched[:limit]

# ----------------- MACRO BRIEFING DIARIO -----------------

def get_latest_macro_briefing(db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """Obtiene el último briefing macroeconómico guardado."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT content, created_at FROM macro_briefing ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"content": row["content"], "created_at": row["created_at"]}
    return None

def save_macro_briefing(content: str, db_path: str = DB_PATH) -> None:
    """Guarda un nuevo briefing macroeconómico generado por IA."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO macro_briefing (content, created_at) VALUES (?, CURRENT_TIMESTAMP)", (content,))
    conn.commit()
    conn.close()

# ----------------- EVOLUCIÓN TEMPORAL DEL SENTIMIENTO -----------------

def get_sentiment_timeline(days: int = 30, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Obtiene el desglose diario de sentimiento para graficar la evolución macroeconómica."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            substr(fecha, 1, 10) as dia,
            COALESCE(SUM(CASE WHEN sentimiento = 'Alcista' THEN 1 ELSE 0 END), 0) as alcistas,
            COALESCE(SUM(CASE WHEN sentimiento = 'Bajista' THEN 1 ELSE 0 END), 0) as bajistas,
            COALESCE(SUM(CASE WHEN sentimiento = 'Neutro' THEN 1 ELSE 0 END), 0) as neutros,
            COUNT(*) as total
        FROM analisis
        WHERE fecha IS NOT NULL AND length(fecha) >= 10
        GROUP BY dia
        ORDER BY dia DESC
        LIMIT ?
    """, (days,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]

# ----------------- SCANNER DE EXPOSICIÓN POR ACTIVO -----------------

def get_asset_intelligence(ticker_symbol: str, db_path: str = DB_PATH) -> Dict[str, Any]:
    """Extrae toda la inteligencia política, señales de compra/venta y catalizadores para un ticker específico."""
    clean_sym = ticker_symbol.upper().replace("$", "").strip()
    if not clean_sym:
        return {}
    all_data = get_all_analyses(limit=1000, db_path=db_path)
    matched_posts = []
    buy_count = 0
    sell_count = 0
    catalysts = []
    
    for item in all_data:
        winners = [str(a).upper().replace("$", "").strip() for a in item.get("activos_ganadores", [])]
        losers = [str(a).upper().replace("$", "").strip() for a in item.get("activos_perdedores", [])]
        affected = [str(a).upper().replace("$", "").strip() for a in item.get("activos_afectados", [])]
        text_match = clean_sym in str(item.get("texto", "")).upper()
        
        is_winner = clean_sym in winners
        is_loser = clean_sym in losers
        is_affected = clean_sym in affected or text_match
        
        if is_winner or is_loser or is_affected:
            matched_posts.append(item)
            if is_winner or item.get("recomendacion") == "Invertir":
                buy_count += 1
            elif is_loser or item.get("recomendacion") == "No invertir / Vender":
                sell_count += 1
            if item.get("tesis_inversion"):
                catalysts.append(item["tesis_inversion"])
                
    total_signals = buy_count + sell_count
    net_bias = round(((buy_count - sell_count) / max(1, total_signals)) * 100, 1) if total_signals > 0 else 0.0
    
    return {
        "symbol": clean_sym,
        "total_mentions": len(matched_posts),
        "buy_signals": buy_count,
        "sell_signals": sell_count,
        "net_bias": net_bias,
        "catalysts": catalysts[:5],
        "posts": matched_posts[:30]
    }

def get_top_mentioned_assets(limit: int = 15, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Devuelve los tickers más afectados por eventos políticos ordenados por frecuencia e impacto neto."""
    all_data = get_all_analyses(limit=1000, db_path=db_path)
    asset_stats: Dict[str, Dict[str, int]] = {}
    
    for item in all_data:
        for w in item.get("activos_ganadores", []):
            sym = str(w).upper().replace("$", "").strip()
            if sym and len(sym) <= 8 and sym not in ["NONE", "NULL", "N/A", "BONOS", "EURO", "DÓLAR"]:
                st = asset_stats.setdefault(sym, {"buys": 0, "sells": 0, "mentions": 0})
                st["buys"] += 1
                st["mentions"] += 1
        for l in item.get("activos_perdedores", []):
            sym = str(l).upper().replace("$", "").strip()
            if sym and len(sym) <= 8 and sym not in ["NONE", "NULL", "N/A", "BONOS", "EURO", "DÓLAR"]:
                st = asset_stats.setdefault(sym, {"buys": 0, "sells": 0, "mentions": 0})
                st["sells"] += 1
                st["mentions"] += 1
                
    result = []
    for sym, s in asset_stats.items():
        total = s["buys"] + s["sells"]
        if total > 0:
            bias = round(((s["buys"] - s["sells"]) / total) * 100, 1)
            result.append({
                "ticker": f"${sym}",
                "symbol": sym,
                "buys": s["buys"],
                "sells": s["sells"],
                "total": total,
                "net_bias": bias,
                "sentiment": "Alcista" if bias > 15 else ("Bajista" if bias < -15 else "Neutral")
            })
            
    result.sort(key=lambda x: x["total"], reverse=True)
    return result[:limit]

# Inicializar y migrar automáticamente al importar
init_db()
