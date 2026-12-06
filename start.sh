#!/bin/sh
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
set -eu

# El monitor vive fuera de Streamlit y sigue funcionando durante recargas web.
python monitor_worker.py &
exec streamlit run app.py --server.address 0.0.0.0 --server.port 8501
