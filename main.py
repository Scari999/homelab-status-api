import httpx2
from fastapi import FastAPI, HTTPException
from prometheus import query, query_value

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}

QUERIES = {
    "memory_used_percent": "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100",
    "disk_used_percent": '(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100',
    "cpu_temp_celsius": 'max(node_hwmon_temp_celsius{chip="platform_coretemp_0"})',
    "uptime_seconds": "time() - node_boot_time_seconds",
}


@app.get("/status")
def status():
    try:
        up = query("up")
        metrics = {name: query_value(promql) for name, promql in QUERIES.items()}
    except httpx2.HTTPError:
        raise HTTPException(status_code=503, detail="Prometheus unreachable")
    targets = {}
    for item in up:
        targets[item["metric"]["instance"]] = item["value"][1] == "1"
    return {"targets": targets, **metrics}
