import os

import httpx2

PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://192.168.1.32:9090")


def query(promql):
    response = httpx2.get(
        f"{PROMETHEUS_URL}/api/v1/query",
        params={"query": promql},
        timeout=5,
    )
    response.raise_for_status()
    return response.json()["data"]["result"]


def query_value(promql):
    result = query(promql)
    if not result:
        return None
    return round(float(result[0]["value"][1]), 1)


if __name__ == "__main__":
    for item in query("up"):
        print(item["metric"]["instance"], item["value"][1])
