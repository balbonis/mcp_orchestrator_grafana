
from fastapi import FastAPI
from fastapi.responses import Response
import logging, time, os
from prometheus_client import Counter, Histogram, generate_latest
from logging_loki import LokiHandler

app = FastAPI()

# Loki optional config
LOKI_URL = os.getenv("LOKI_URL")
LOKI_USER = os.getenv("LOKI_USER")
LOKI_API_KEY = os.getenv("LOKI_API_KEY")

root = logging.getLogger()
root.setLevel(logging.INFO)

if LOKI_URL and LOKI_API_KEY:
    handler = LokiHandler(
        url=LOKI_URL,
        tags={"app": "mcp_sync"},
        auth=(LOKI_USER, LOKI_API_KEY),
        version="1",
    )
    root.addHandler(handler)

REQ = Counter("mcp_requests_total", "Total MCP requests")
LAT = Histogram("mcp_request_latency_seconds", "Latency seconds")

@app.get("/health")
def health():
    logging.info("health_check")
    return {"status": "ok"}

@app.get("/services")
def services():
    return {
        "openai_stt": {"mode": "async", "protocol": "http"},
        "elevenlabs_tts": {"mode": "sync", "protocol": "http"},
        "n8n_validator": {"mode": "sync", "protocol": "http"},
    }

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")

@app.post("/orchestrate")
def orchestrate(body: dict):
    start = time.time()
    REQ.inc()

    text = body.get("text", "")
    user_id = body.get("user_id", "unknown")
    logging.info(f"request_start user={user_id} text={text}")

    # Simple flow: detect food order
    if "order" in text.lower():
        reply = "Nice, let's order food!"
    else:
        reply = "Echo: " + text

    latency = time.time() - start
    LAT.observe(latency)

    logging.info(f"request_end user={user_id} latency={latency}")

    return {
        "reply_text": reply,
        "latency": latency
    }
