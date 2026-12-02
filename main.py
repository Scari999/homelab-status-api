import time

import httpx2
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from prometheus import query, query_value

app = FastAPI()


REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency in seconds", ["path"]
)
KNOWN_PATHS = {"/health", "/status", "/metrics"}


@app.middleware("http")
async def track_requests(request, call_next):
    start = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        path = request.url.path if request.url.path in KNOWN_PATHS else "other"
        LATENCY.labels(path=path).observe(time.perf_counter() - start)
        REQUESTS.labels(method=request.method, path=path, status=status_code).inc()


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {"status": "ok"}


QUERIES = {
    "memory_used_percent": (
        "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100"
    ),
    "disk_used_percent": (
        '(1 - node_filesystem_avail_bytes{mountpoint="/"} / '
        'node_filesystem_size_bytes{mountpoint="/"}) * 100'
    ),
    "cpu_temp_celsius": 'max(node_hwmon_temp_celsius{chip="platform_coretemp_0"})',
    "uptime_seconds": "time() - node_boot_time_seconds",
}


@app.get("/status")
def status():
    try:
        up = query("up")
        readings = {name: query_value(promql) for name, promql in QUERIES.items()}
    except httpx2.HTTPError:
        raise HTTPException(status_code=503, detail="Prometheus unreachable")
    targets = {}
    for item in up:
        targets[item["metric"]["instance"]] = item["value"][1] == "1"
    return {"targets": targets, **readings}
