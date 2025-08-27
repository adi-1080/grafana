import logging
import random
import time
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import os

# --- Logging to a file so Promtail can scrape it ---
# (Promtail will read /logs/app.log from a shared volume)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler("/logs/app.log"),
        logging.StreamHandler(),  # still print to stdout too
    ],
)
logger = logging.getLogger("fastapi-app")

app = FastAPI(title="FastAPI Dummy Service", version="1.0.0")

# --- Prometheus metrics ---
try:
    from prometheus_fastapi_instrumentator import Instrumentator

    Instrumentator().instrument(app).expose(app, endpoint="/metrics")
    logger.info("Prometheus metrics instrumentation enabled.")
except Exception as e:
    logger.exception("Failed to enable Prometheus instrumentation: %s", e)

# --- OpenTelemetry tracing ---
# Export traces to Tempo via OTLP HTTP (default: http://tempo:4318)
try:
    from opentelemetry import trace
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor

    resource = Resource(attributes={SERVICE_NAME: "fastapi-app"})
    tracer_provider = TracerProvider(resource=resource)
    span_exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://tempo:4318/v1/traces")
    )
    span_processor = BatchSpanProcessor(span_exporter)
    tracer_provider.add_span_processor(span_processor)
    trace.set_tracer_provider(tracer_provider)

    FastAPIInstrumentor.instrument_app(app)
    RequestsInstrumentor().instrument()
    logger.info("OpenTelemetry tracing enabled (OTLP HTTP to Tempo).")
except Exception as e:
    logger.exception("Failed to enable tracing: %s", e)


@app.middleware("http")
async def add_request_logging(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start) * 1000
    logger.info(
        "method=%s path=%s status=%s duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/hello")
def hello(name: str = "world"):
    # Simulate variable latency and occasional errors to make metrics interesting
    sleep_ms = random.randint(10, 400)
    time.sleep(sleep_ms / 1000.0)

    if random.random() < 0.05:
        logger.warning("Simulated error for name=%s", name)
        return JSONResponse(status_code=500, content={"error": "simulated error"})

    msg = f"Hello, {name}! (slept {sleep_ms}ms)"
    logger.info("Handled /hello name=%s", name)
    return {"message": msg}


@app.get("/")
def root():
    return {"ok": True, "endpoints": ["/hello?name=You", "/metrics"]}
