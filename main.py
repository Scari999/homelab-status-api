import httpx2
from fastapi import FastAPI, HTTPException
from prometheus import query

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/status")
def status():
    try:
        results = query("up")
    except httpx2.HTTPError:
        raise HTTPException(status_code=503, detail="Prometheus unreachable")
    targets = {}
    for item in results:
        targets[item["metric"]["instance"]] = item["value"][1] == "1"
    return {"targets": targets}
