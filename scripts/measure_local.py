"""Measure bounded local requests against Veyora's public synthetic demo."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter

import httpx


def measure(origin, path, workers, samples):
    with httpx.Client(base_url=origin, timeout=20, trust_env=False) as client:
        client.get(path).raise_for_status()

        def request(_):
            start = perf_counter()
            response = client.get(path)
            response.raise_for_status()
            return (perf_counter() - start) * 1000

        start = perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as executor:
            timings = sorted(executor.map(request, range(samples)))
        return {"path": path, "concurrency": workers, "requests": samples,
                "median_ms": round(median(timings), 1),
                "p95_ms": round(timings[(95 * samples + 99) // 100 - 1], 1),
                "requests_per_second": round(samples / (perf_counter() - start), 2)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:3015")
    args = parser.parse_args()
    if args.origin not in {"http://127.0.0.1:3015", "http://localhost:3015"}:
        parser.error("This benchmark targets the local synthetic review stack on port 3015.")
    print(json.dumps([measure(args.origin, "/", 1, 20), measure(args.origin, "/api/v1/demo", 1, 20),
                      measure(args.origin, "/api/v1/demo", 4, 40)], indent=2))
