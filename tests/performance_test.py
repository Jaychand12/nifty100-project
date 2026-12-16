
import time
import requests
import statistics

BASE_URL = "http://127.0.0.1:8000"

ENDPOINTS = [
    "/api/v1/health",
    "/api/v1/companies",
    "/api/v1/sectors",
    "/api/v1/screener/presets",
    "/api/v1/market-cap",
]

results = {}

for endpoint in ENDPOINTS:
    response_times = []
    failures = 0

    for _ in range(50):
        start = time.perf_counter()

        try:
            response = requests.get(
                BASE_URL + endpoint,
                timeout=10
            )

            elapsed = (time.perf_counter() - start) * 1000
            response_times.append(elapsed)

            if response.status_code != 200:
                failures += 1

        except requests.RequestException:
            failures += 1

    if response_times:
        results[endpoint] = {
            "requests": 50,
            "successful": len(response_times),
            "average_ms": round(statistics.mean(response_times), 2),
            "max_ms": round(max(response_times), 2),
            "failures": failures,
        }

for endpoint, stats in results.items():
    print(f"\nEndpoint: {endpoint}")
    for key, value in stats.items():
        print(f"{key}: {value}")
