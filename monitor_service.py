"""Servicio de monitorización independiente de la interfaz Streamlit.

El proceso que ejecuta este módulo no depende de una sesión web: obtiene su
configuración de SQLite y puede continuar aunque el navegador se cierre.
"""

import datetime as dt
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import analyzer
import config
import data_fetcher
import database as db


PROJECT_DIR = Path(__file__).resolve().parent
PID_FILE = PROJECT_DIR / ".monitor_worker.pid"


def _now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _pid_is_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        # os.kill(pid, 0) devuelve WinError 87 en Windows; OpenProcess es la
        # comprobación equivalente y no altera el proceso.
        process_query_limited_information = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


def worker_is_running() -> bool:
    try:
        return _pid_is_running(int(PID_FILE.read_text(encoding="utf-8").strip()))
    except (OSError, ValueError):
        return False


def ensure_worker_running() -> bool:
    """Inicia el monitor en un proceso separado si todavía no está activo."""
    if worker_is_running():
        return False

    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        [sys.executable, str(PROJECT_DIR / "monitor_worker.py")],
        cwd=str(PROJECT_DIR),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
        close_fds=True,
    )
    return True


def get_monitor_status() -> Dict[str, Any]:
    try:
        interval_minutes = max(1, int(db.get_setting("monitor_interval_minutes", config.DEFAULT_AUTO_REFRESH_MINUTES)))
    except (TypeError, ValueError):
        interval_minutes = config.DEFAULT_AUTO_REFRESH_MINUTES
    return {
        "enabled": db.get_setting("monitor_enabled", "true").lower() == "true",
        "interval_minutes": interval_minutes,
        "last_sync": db.get_setting("monitor_last_sync", "Aún no ejecutado"),
        "last_result": db.get_setting("monitor_last_result", "Pendiente"),
        "last_error": db.get_setting("monitor_last_error", ""),
        "running": worker_is_running(),
    }


def set_monitor_preferences(enabled: bool, interval_minutes: int) -> None:
    db.set_setting("monitor_enabled", str(bool(enabled)).lower())
    db.set_setting("monitor_interval_minutes", max(1, int(interval_minutes)))


def dispatch_webhook_alert(post: Dict[str, Any], analysis: Dict[str, Any]) -> None:
    """Envía una alerta en tiempo real a Discord/Slack/Telegram si el evento tiene alta relevancia."""
    webhook_url = db.get_setting("webhook_url", "").strip()
    if not webhook_url:
        return
    
    relevance = str(analysis.get("nivel_relevancia", "")).lower()
    rec = str(analysis.get("recomendacion", "")).lower()
    if "alta" not in relevance and "invertir" not in rec:
        return
        
    try:
        import requests
        icon = "🟢 COMPRA" if "invertir" in rec and "no" not in rec else "🔴 RIESGO / VENTA"
        author = post.get("autor", "Líder Político")
        summary = analysis.get("tesis_inversion") or analysis.get("justificacion") or post.get("texto", "")[:200]
        winners = ", ".join(analysis.get("activos_ganadores", [])) or "N/A"
        losers = ", ".join(analysis.get("activos_perdedores", [])) or "N/A"
        
        payload = {
            "content": (
                f"🚨 **POLITISIGNAL AI** | {icon}\n"
                f"**Emisor:** {author} ({post.get('plataforma', '')})\n"
                f"**Tesis:** {summary[:300]}\n"
                f"📈 **Ganadores:** {winners} | 📉 **Perdedores:** {losers}\n"
                f"🔗 {post.get('url', '')}"
            )
        }
        requests.post(webhook_url, json=payload, timeout=5)
    except Exception as e:
        print(f"[Webhook Error]: {e}")


def scan_once(api_key: Optional[str] = None, model: Optional[str] = None) -> Tuple[int, Optional[str]]:
    """Sincroniza fuentes y guarda el resultado; es seguro llamarlo desde UI o worker."""
    api_key = api_key or db.get_setting("api_key", config.GROQ_API_KEY)
    model = model or db.get_setting("selected_model", config.GROQ_MODEL)
    if not api_key:
        error = "No se ha configurado la API Key de Groq."
        db.set_setting("monitor_last_error", error)
        return 0, error

    db.set_setting("monitor_last_error", "")
    db.set_setting("monitor_last_result", "Sincronización en curso")
    try:
        posts = data_fetcher.fetch_all_sources()
        new_posts = [post for post in posts if not db.post_exists(post["id"])]
        analyzed_count = 0
        failures = 0
        for post in new_posts:
            try:
                analysis = analyzer.analyze_political_post(
                    author=post["autor"], platform=post["plataforma"], text=post["texto"],
                    api_key=api_key, model=model,
                )
                if db.save_analysis(post, analysis):
                    analyzed_count += 1
                    dispatch_webhook_alert(post, analysis)
                time.sleep(0.5)
            except Exception as exc:
                failures += 1
                print(f"[Error Escaneo] {post.get('id', 'sin-id')}: {exc}")

        db.set_setting("monitor_last_sync", _now())
        db.set_setting("monitor_last_result", f"{analyzed_count} nuevas; {failures} con error")
        if failures:
            db.set_setting("monitor_last_error", f"{failures} publicaciones no pudieron analizarse; se reintentará en el próximo ciclo.")
        return analyzed_count, None
    except Exception as exc:
        error = f"Error al consultar las fuentes: {exc}"
        db.set_setting("monitor_last_sync", _now())
        db.set_setting("monitor_last_result", "Error de sincronización")
        db.set_setting("monitor_last_error", error)
        return 0, error
