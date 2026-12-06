# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
Módulo de Análisis de Inteligencia Artificial mediante Groq SDK.
Incluye monitoreo de cuota en tiempo real (RPM/TPM), failover automático de modelos y extracción estructurada de tesis de inversión.
"""

import json
import re
import time
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from groq import Groq
import config

# Almacenamiento global en memoria de la cuota restante
LATEST_QUOTA_INFO = {
    "limit_requests": 1000,
    "remaining_requests": 1000,
    "limit_tokens": 8000,
    "remaining_tokens": 8000,
    "reset_requests": "N/A",
    "reset_tokens": "N/A",
    "last_updated": "Pendiente de primer análisis",
    "active_model": config.GROQ_MODEL,
    "switched_from": None
}

def reset_quota_info(model_name: Optional[str] = None) -> None:
    """Descarta los límites del modelo anterior antes de consultar el nuevo."""
    LATEST_QUOTA_INFO.update({
        "limit_requests": 1000,
        "remaining_requests": 1000,
        "limit_tokens": 8000,
        "remaining_tokens": 8000,
        "reset_requests": "Consultando…",
        "reset_tokens": "N/A",
        "last_updated": "Pendiente de primer análisis",
        "active_model": model_name or config.GROQ_MODEL,
        "switched_from": None,
    })

class FinancialAnalysisResult(BaseModel):
    """Esquema de validación para la respuesta de análisis financiero y tesis de inversión."""
    interes_financiero: bool = Field(
        description="Indica si la publicación tiene implicaciones económicas o financieras relevantes"
    )
    sentimiento: str = Field(
        description="Sentimiento del mercado derivado: 'Alcista', 'Bajista' o 'Neutro'"
    )
    recomendacion: str = Field(
        description="Acción sugerida: 'Invertir', 'No invertir / Vender' o 'Sin interés'"
    )
    accion_inversion: str = Field(
        default="SIN ACCIÓN",
        description="Tipo de orden de trading: 'COMPRAR / LARGOS', 'VENDER / CORTOS', 'COBERTURA' o 'SIN ACCIÓN'"
    )
    tesis_inversion: str = Field(
        default="",
        description="Instrucción explícita de en qué invertir, activos recomendados y estrategia de entrada/salida."
    )
    activos_ganadores: list[str] = Field(
        default_factory=list,
        description="Tickers, ETFs o acciones específicas favorecidas para COMPRAR (ej: ['$F', '$GM', 'ETF:XLI', 'Oro'])"
    )
    activos_perdedores: list[str] = Field(
        default_factory=list,
        description="Tickers, sectores o empresas perjudicadas a VENDER o EVITAR (ej: ['$TM', 'Automotriz Europeo'])"
    )
    activos_afectados: list[str] = Field(
        default_factory=list,
        description="Lista general de sectores, commodities, divisas o índices afectados"
    )
    nivel_relevancia: str = Field(
        description="Nivel de impacto en los mercados: 'Alta', 'Media' o 'Baja'"
    )
    justificacion: str = Field(
        description="Explicación concisa y directa en 1-2 frases del razonamiento económico macro/micro."
    )

SYSTEM_PROMPT = """Eres un estratega jefe de inversiones y gestor de carteras cuantitativo.
Tu objetivo es analizar declaraciones de líderes políticos mundiales para detectar oportunidades de trading con nombres claros de empresas, tickers y órdenes precisas (COMPRAR vs VENDER).

Debes responder OBLIGATORIAMENTE en formato JSON puro con la siguiente estructura exacta:
{
  "interes_financiero": true | false,
  "sentimiento": "Alcista" | "Bajista" | "Neutro",
  "recomendacion": "Invertir" | "No invertir / Vender" | "Sin interés",
  "accion_inversion": "COMPRAR / LARGOS" | "VENDER / CORTOS" | "COBERTURA" | "SIN ACCIÓN",
  "tesis_inversion": "Instrucción clara y directa de en qué invertir exactamente.",
  "activos_ganadores": ["$TICKER1", "$TICKER2", "Nombre Empresa"],
  "activos_perdedores": ["$TICKER_PERJUDICADO1", "Empresa Afectada"],
  "activos_afectados": ["Sector 1", "Sector 2"],
  "nivel_relevancia": "Alta" | "Media" | "Baja",
  "justificacion": "Explicación macroeconómica concisa en 1 o 2 frases."
}

Reglas críticas:
1. NO incluyas NUNCA etiquetas HTML ni código markdown en los arrays. Solo cadenas limpias (ej: "$F", "$GM", "$IBE.MC", "$RHM.DE").
2. Si el mensaje no tiene impacto fiscal, regulatorio o de tipos:
   - "interes_financiero": false, "sentimiento": "Neutro", "recomendacion": "Sin interés", "accion_inversion": "SIN ACCIÓN"
   - "tesis_inversion": "Sin impacto económico relevante.", "activos_ganadores": [], "activos_perdedores": [], "activos_afectados": []
3. Si contiene medidas económicas reales:
   - "interes_financiero": true
   - Identifica siempre empresas y tickers en 'activos_ganadores' (para comprar) y 'activos_perdedores' (para vender o evitar).
"""

def sanitize_tickers(items: Any) -> List[str]:
    """Limpia y desinfecta la lista de tickers para eliminar etiquetas HTML, saltos o basura."""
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

def get_groq_client(api_key: Optional[str] = None) -> Groq:
    """Instancia y devuelve el cliente oficial de Groq."""
    key = api_key or config.GROQ_API_KEY
    if not key:
        raise ValueError("GROQ_API_KEY no configurada. Añádela en el archivo .env o en la interfaz.")
    return Groq(api_key=key)

def update_quota_from_headers(headers: Any, active_model: str) -> None:
    """Actualiza el diccionario de cuota restante a partir de las cabeceras de Groq."""
    try:
        if hasattr(headers, "get"):
            rem_req = headers.get("x-ratelimit-remaining-requests")
            lim_req = headers.get("x-ratelimit-limit-requests")
            rem_tok = headers.get("x-ratelimit-remaining-tokens")
            lim_tok = headers.get("x-ratelimit-limit-tokens")
            rst_req = headers.get("x-ratelimit-reset-requests")
            rst_tok = headers.get("x-ratelimit-reset-tokens")

            if rem_req is not None:
                LATEST_QUOTA_INFO["remaining_requests"] = int(rem_req)
            if lim_req is not None:
                LATEST_QUOTA_INFO["limit_requests"] = int(lim_req)
            if rem_tok is not None:
                LATEST_QUOTA_INFO["remaining_tokens"] = int(rem_tok)
            if lim_tok is not None:
                LATEST_QUOTA_INFO["limit_tokens"] = int(lim_tok)
            if rst_req:
                LATEST_QUOTA_INFO["reset_requests"] = rst_req
            if rst_tok:
                LATEST_QUOTA_INFO["reset_tokens"] = rst_tok

            LATEST_QUOTA_INFO["active_model"] = active_model
            LATEST_QUOTA_INFO["last_updated"] = time.strftime("%H:%M:%S")
    except Exception as e:
        print(f"[Aviso Cuota]: {e}")

def get_quota_info(api_key: Optional[str] = None, model: Optional[str] = None) -> Dict[str, Any]:
    """Retorna la información de cuota en tiempo real sincronizada con el modelo seleccionado."""
    key = api_key or config.GROQ_API_KEY
    target_model = model or LATEST_QUOTA_INFO.get("active_model", config.GROQ_MODEL)
    
    if target_model:
        LATEST_QUOTA_INFO["active_model"] = target_model

    if key and LATEST_QUOTA_INFO["last_updated"] == "Pendiente de primer análisis":
        try:
            client = get_groq_client(key)
            raw = client.chat.completions.with_raw_response.create(
                model=target_model,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1
            )
            update_quota_from_headers(raw.headers, target_model)
        except Exception:
            pass
    return LATEST_QUOTA_INFO

def set_active_model_info(model_name: str) -> None:
    """Actualiza manualmente el modelo activo en la cuota."""
    LATEST_QUOTA_INFO["active_model"] = model_name

def get_available_models(api_key: Optional[str] = None) -> List[str]:
    """Obtiene dinámicamente los modelos disponibles en la cuenta de Groq."""
    try:
        client = get_groq_client(api_key)
        model_list = client.models.list()
        chat_models = []
        for m in model_list.data:
            if "whisper" not in m.id and "guard" not in m.id:
                chat_models.append(m.id)
        if chat_models:
            return sorted(chat_models)
    except Exception:
        pass
    return [
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "groq/compound",
        "groq/compound-mini"
    ]

def clean_json_text(text: str) -> str:
    """Limpia el texto devuelto por el LLM para extraer el JSON válido."""
    text = text.strip()
    match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
    if match:
        return match.group(1).strip()
    return text

def analyze_political_post(
    author: str,
    platform: str,
    text: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analiza un post político con Failover Automático de modelos si se agota la cuota (429) o falla el modelo.
    Captura y actualiza los límites de cuota (RPM/TPM) en tiempo real con throttling adaptativo.
    """
    selected_model = model or config.GROQ_MODEL
    key = api_key or config.GROQ_API_KEY

    if not text or len(text.strip()) < 10:
        return {
            "interes_financiero": False,
            "sentimiento": "Neutro",
            "recomendacion": "Sin interés",
            "accion_inversion": "SIN ACCIÓN",
            "tesis_inversion": "Texto insuficiente para evaluación.",
            "activos_ganadores": [],
            "activos_perdedores": [],
            "activos_afectados": [],
            "nivel_relevancia": "Baja",
            "justificacion": "Sin contenido analizable."
        }

    # Throttling preventivo: si quedan pocos tokens en la ventana del minuto, esperar brevemente
    rem_tok = LATEST_QUOTA_INFO.get("remaining_tokens", 8000)
    if rem_tok is not None and rem_tok < 1200:
        time.sleep(2.0)

    user_prompt = f"""Analiza la siguiente publicación política y extrae la tesis de inversión con activos recomendados:
- Autor: {author}
- Plataforma: {platform}
- Contenido:
\"\"\"{text.strip()}\"\"\"

Genera la evaluación financiera estricta en formato JSON con empresas/tickers ganadores, perdedores y tesis de inversión."""

    client = get_groq_client(key)

    # Cascada de modelos optimizada con modelos activos y funcionales
    priority_cascade = [
        selected_model,
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "groq/compound"
    ]
    models_to_try = list(dict.fromkeys(priority_cascade))

    last_exception = None
    original_model = selected_model

    for current_model in models_to_try:
        try:
            # Llamada con with_raw_response para extraer encabezados de cuota (RPM / TPM)
            raw_response = client.chat.completions.with_raw_response.create(
                model=current_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=700
            )

            # Actualizar cuota con cabeceras de respuesta
            update_quota_from_headers(raw_response.headers, current_model)

            # Si se conmutó de modelo por fallo del original
            if current_model != original_model:
                LATEST_QUOTA_INFO["switched_from"] = original_model
                print(f"[Failover Groq]: Cuota agotada en {original_model}. Conmutado automáticamente a {current_model}.")

            parsed_resp = raw_response.parse()
            raw_content = parsed_resp.choices[0].message.content
            cleaned_json = clean_json_text(raw_content)
            data = json.loads(cleaned_json)

            # Sanitizar tickers contra etiquetas HTML o textos sucios
            data["activos_ganadores"] = sanitize_tickers(data.get("activos_ganadores", []))
            data["activos_perdedores"] = sanitize_tickers(data.get("activos_perdedores", []))
            data["activos_afectados"] = sanitize_tickers(data.get("activos_afectados", []))

            # Validar y normalizar con Pydantic
            validated = FinancialAnalysisResult(**data)
            return validated.model_dump()

        except Exception as e:
            error_str = str(e).lower()
            last_exception = e
            
            # Si el error es de cuota (429 Rate Limit), modelo no disponible (404) o servidor (503/500):
            # pasar inmediatamente al siguiente modelo de la cascada
            if any(k in error_str for k in ["429", "rate_limit", "quota", "model_not_found", "does not exist", "404", "503", "overloaded"]):
                print(f"[Aviso Failover]: Modelo {current_model} no disponible o con cuota agotada ({e}). Intentando siguiente modelo...")
                continue
                
            if "api_key" in error_str or "authentication" in error_str or "401" in error_str:
                raise ValueError(f"Error de autenticación Groq: Clave API inválida ({e})")
            
            if isinstance(e, json.JSONDecodeError):
                return {
                    "interes_financiero": False,
                    "sentimiento": "Neutro",
                    "recomendacion": "Sin interés",
                    "accion_inversion": "SIN ACCIÓN",
                    "tesis_inversion": "Error de parseo JSON de la IA.",
                    "activos_ganadores": [],
                    "activos_perdedores": [],
                    "activos_afectados": [],
                    "nivel_relevancia": "Baja",
                    "justificacion": f"Respuesta de IA no parseable a JSON: {str(e)[:100]}"
                }

    raise RuntimeError(f"Error al analizar con Groq (todos los modelos de respaldo fallaron): {last_exception}")

def generate_macro_briefing(
    signals: List[Dict[str, Any]],
    api_key: Optional[str] = None,
    model: Optional[str] = None
) -> str:
    """
    Genera un informe institucional macroeconómico a partir de las señales políticas más recientes.
    Aplica failover automático y produce un memorándum ejecutivo en Markdown.
    """
    key = api_key or config.GROQ_API_KEY
    selected_model = model or config.GROQ_MODEL
    client = get_groq_client(key)

    compact_signals = []
    for s in signals[:12]:
        autor = s.get("autor", "Líder")
        rec = s.get("recomendacion", "Sin interés")
        w = s.get("activos_ganadores", [])
        l = s.get("activos_perdedores", [])
        tesis = (s.get("tesis_inversion") or s.get("justificacion") or "")[:120]
        compact_signals.append(f"- [{s.get('fecha', '')}] {autor} ({rec}) | Comprar: {w} | Vender: {l} | Tesis: {tesis}")

    prompt_signals = "\n".join(compact_signals) if compact_signals else "No hay señales recientes destacadas."

    system_instruction = """Eres el Director Global de Estrategia Macroeconómica de un fondo de inversión institucional.
Tu tarea es redactar un memorándum ejecutivo matutino ('Morning Macro Note') en español, directo, riguroso y cuantitativo, basado en las últimas decisiones de bancos centrales y líderes políticos.
Usa títulos claros en Markdown, viñetas y nombres precisos de empresas/tickers."""

    user_query = f"""Analiza estas decisiones y comunicados políticos recientes y sintetiza el memorándum estratégico:

{prompt_signals}

Estructura obligatoria:
### 📌 1. Contexto Macroeconómico Dominante
(2 o 3 frases sobre el sesgo de política monetaria, comercio y regulación)

### 🟢 2. Top 3 Oportunidades Claras de Compra (Largo)
(3 activos o sectores con catalizador político alcista directo)

### 🔴 3. Top 3 Riesgos Geopolíticos y Coberturas (Corto / Evitar)
(3 activos o sectores perjudicados a evitar o cubrir)

### ⚖️ 4. Asignación Táctica de Cartera
(Recomendación concisa de exposición a renta variable, defensivos vs cíclicos)"""

    priority_cascade = [
        selected_model,
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "groq/compound"
    ]
    models_to_try = list(dict.fromkeys(priority_cascade))

    for cur_model in models_to_try:
        try:
            resp = client.chat.completions.create(
                model=cur_model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_query}
                ],
                temperature=0.2,
                max_tokens=900
            )
            return resp.choices[0].message.content
        except Exception as e:
            err_msg = str(e).lower()
            if any(k in err_msg for k in ["429", "rate_limit", "quota", "404", "503"]):
                continue
            raise e

    return "No fue posible generar el informe macroeconómico en este momento por límites de cuota de la IA."

