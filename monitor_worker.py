# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Proceso persistente para el escaneo automático.

Ejecutar con: python monitor_worker.py
Solo puede existir una instancia por proyecto.
"""

import os
import time

import database as db
import monitor_service


def _acquire_lock():
    lock_path = monitor_service.PROJECT_DIR / ".monitor_worker.lock"
    handle = open(lock_path, "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            if not handle.read(1):
                handle.seek(0)
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError:
        handle.close()
        return None


def main() -> None:
    db.init_db()
    lock = _acquire_lock()
    if lock is None:
        return
    monitor_service.PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    try:
        while True:
            status = monitor_service.get_monitor_status()
            if not status["enabled"]:
                time.sleep(5)
                continue
            monitor_service.scan_once()
            # Se releen ajustes en cada ciclo; el máximo de espera permite aplicar cambios pronto.
            interval_seconds = status["interval_minutes"] * 60
            for _ in range(max(1, interval_seconds // 5)):
                time.sleep(5)
                if not monitor_service.get_monitor_status()["enabled"]:
                    break
    finally:
        try:
            if monitor_service.worker_is_running():
                monitor_service.PID_FILE.unlink(missing_ok=True)
        finally:
            lock.close()


if __name__ == "__main__":
    main()
