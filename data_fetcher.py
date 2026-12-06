# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
Módulo de Ingesta Veloz de Datos para Political Sentiment Analyzer.
Gestiona la descarga concurrente de feeds RSS, notas de prensa y la API pública de Truth Social (Donald Trump).
Normaliza todas las fechas de publicación a formato ISO estándar YYYY-MM-DD HH:MM:SS para ordenación cronológica exacta.
"""

import hashlib
import time
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import html
import feedparser
import requests
from bs4 import BeautifulSoup
import dateutil.parser
import config

# Headers para simular un navegador real y evitar bloqueos de endpoints públicos
HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, application/xhtml+xml, application/xml;q=0.9, */*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

# ID de la cuenta pública de Donald Trump en la API de Truth Social
TRUMP_ACCOUNT_ID = "107780257626128497"

def normalize_date_to_iso(date_input: Any) -> str:
    """Normaliza cualquier formato de fecha (RSS, GMT, ISO, struct_time) a 'YYYY-MM-DD HH:MM:SS'."""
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

def clean_html(raw_html: str) -> str:
    """Extrae texto limpio y legible eliminando etiquetas HTML, decodificando entidades y compactando espacios."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for script_or_style in soup(["script", "style", "nav", "footer", "header"]):
        script_or_style.decompose()
    text = soup.get_text(separator=" ")
    unescaped = html.unescape(" ".join(text.split()))
    return unescaped

def generate_post_id(author: str, text: str, url: Optional[str] = None) -> str:
    """Genera un identificador único SHA-256 determinista para cada publicación."""
    unique_string = f"{author}_{url or ''}_{text[:120]}"
    return hashlib.sha256(unique_string.encode("utf-8")).hexdigest()[:16]

def fetch_trump_truth_social_posts(max_posts: int = 40) -> List[Dict[str, Any]]:
    """
    Descarga publicaciones directamente desde la API pública de Truth Social
    de Donald Trump (@realDonaldTrump) de forma 100% gratuita y normaliza sus fechas reales de publicación.
    """
    results: List[Dict[str, Any]] = []
    base_url = f"https://truthsocial.com/api/v1/accounts/{TRUMP_ACCOUNT_ID}/statuses"
    
    max_id = None
    fetched_count = 0

    while fetched_count < max_posts:
        params = {"limit": min(40, max_posts - fetched_count)}
        if max_id:
            params["max_id"] = max_id

        try:
            resp = requests.get(base_url, headers=HTTP_HEADERS, params=params, timeout=config.REQUEST_TIMEOUT_SECONDS)
            if resp.status_code != 200:
                break

            statuses = resp.json()
            if not isinstance(statuses, list) or not statuses:
                break

            for item in statuses:
                content_html = item.get("content", "")
                raw_text = clean_html(content_html)
                
                # Descartar retweets vacíos o publicaciones sin texto suficiente
                clean_stripped = raw_text.strip()
                if (
                    not clean_stripped 
                    or len(clean_stripped) < 20 
                    or clean_stripped.startswith("RT:") 
                    or clean_stripped.startswith("RT @")
                    or clean_stripped.startswith("RT ")
                    or clean_stripped == "RT"
                ):
                    continue

                post_id_num = item.get("id")
                post_url = item.get("url") or f"https://truthsocial.com/@realDonaldTrump/posts/{post_id_num}"
                published_iso = normalize_date_to_iso(item.get("created_at"))
                
                post_id = generate_post_id("Donald Trump", raw_text, post_url)

                results.append({
                    "id": post_id,
                    "autor": "Donald Trump",
                    "plataforma": "Truth Social",
                    "texto": raw_text[:1000],
                    "fecha": published_iso,
                    "url": post_url
                })
                fetched_count += 1
                if fetched_count >= max_posts:
                    break

            max_id = statuses[-1].get("id")

        except Exception as e:
            print(f"[Aviso Truth Social API]: {e}")
            break

    return results

def fetch_single_rss_source(source: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Descarga y parsea un feed RSS individual normalizando su fecha de publicación."""
    results = []
    url = source.get("url")
    author = source.get("autor", "Líder Político")
    platform = source.get("plataforma", "RSS")

    if not url:
        return results

    try:
        response = requests.get(url, headers=HTTP_HEADERS, timeout=config.REQUEST_TIMEOUT_SECONDS)
        if response.status_code != 200:
            return results

        feed = feedparser.parse(response.content)

        for entry in feed.entries[:15]:
            title = entry.get("title", "").strip()
            summary = entry.get("summary", "") or entry.get("description", "")
            cleaned_summary = clean_html(summary)

            if title and cleaned_summary and title not in cleaned_summary:
                full_text = f"{title}. {cleaned_summary}"
            else:
                full_text = title or cleaned_summary

            if not full_text or len(full_text.strip()) < 15:
                continue

            entry_url = entry.get("link", "")
            
            # Extraer y normalizar fecha real de publicación
            raw_date = entry.get("published_parsed") or entry.get("updated_parsed") or entry.get("published") or entry.get("updated")
            published_iso = normalize_date_to_iso(raw_date)

            post_id = generate_post_id(author, full_text, entry_url)

            results.append({
                "id": post_id,
                "autor": author,
                "plataforma": platform,
                "texto": full_text[:1000],
                "fecha": published_iso,
                "url": entry_url
            })

    except Exception as e:
        print(f"[Aviso RSS Feed] {author} ({url}): {e}")

    return results

def fetch_all_sources(sources: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """
    Ejecuta la ingesta concurrente multihilo de todas las fuentes RSS activas
    junto con la ingesta automática de Truth Social de Donald Trump.
    """
    target_sources = sources or config.MONITORED_SOURCES
    # Truth Social se consulta mediante su API pública, más completa y estable
    # que el RSS. Excluir el RSS evita analizar dos veces el mismo mensaje.
    active_sources = [
        s for s in target_sources
        if s.get("activo", True) and s.get("id") != "truth_social_trump_rss"
    ]

    all_posts: List[Dict[str, Any]] = []
    seen_ids = set()

    with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
        futures = {
            executor.submit(fetch_single_rss_source, src): src for src in active_sources
        }
        # Ingesta simultánea automática de Truth Social de Donald Trump (hasta 40 posts recientes)
        trump_future = executor.submit(fetch_trump_truth_social_posts, 40)

        for future in as_completed(futures):
            try:
                source_posts = future.result()
                for p in source_posts:
                    if p["id"] not in seen_ids:
                        seen_ids.add(p["id"])
                        all_posts.append(p)
            except Exception as e:
                print(f"[Error en Worker RSS]: {e}")

        try:
            trump_posts = trump_future.result()
            for p in trump_posts:
                if p["id"] not in seen_ids:
                    seen_ids.add(p["id"])
                    all_posts.append(p)
        except Exception as e:
            print(f"[Error en Worker Truth Social]: {e}")

    return all_posts
