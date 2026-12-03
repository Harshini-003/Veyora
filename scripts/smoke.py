"""Exercise a running Veyora stack through the frontend proxy."""
import argparse
import time
import uuid

import httpx


def check(response, expected):
    if response.status_code != expected:
        raise RuntimeError(f"{response.request.method} {response.request.url.path}: "
                           f"expected {expected}, got {response.status_code}: {response.text[:250]}")
    return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web", default="http://127.0.0.1:3000")
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    arguments = parser.parse_args()
    started = time.perf_counter()
    check(httpx.get(arguments.api + "/health/ready"), 200)
    with httpx.Client(base_url=arguments.web, timeout=30) as client:
        check(client.get("/"), 200)
        assert check(client.get("/api/v1/demo"), 200).json()["dataset"]["version"] == "synthetic-v1"
        account = {"email": f"smoke-{uuid.uuid4().hex}@example.test", "password": uuid.uuid4().hex}
        session = check(client.post("/api/v1/auth/register", json=account), 201).json()
        headers = {"X-CSRF-Token": session["csrf"]}
        uploaded = check(client.post("/api/v1/datasets?extension=csv", headers=headers,
                                     content=b"date,product,quantity\n2025-01-01,Atlas,2\n"), 201).json()
        try:
            assert check(client.get("/api/v1/analytics/" + uploaded["id"]), 200).json()["overview"]["units_sold"] == 2
            job = check(client.post("/api/v1/forecasting", headers=headers,
                                    json={"dataset": "demo", "days": 7, "advanced": True}), 202).json()
            clock = time.perf_counter()
            while time.perf_counter() - clock < 90:
                result = check(client.get("/api/v1/jobs/" + job["id"]), 200).json()
                if result["state"] in ("completed", "failed"):
                    break
                time.sleep(.5)
            assert result["state"] == "completed", result
            assert len(result["result"]["predictions"]) == 7
            assert len(result["result"]["models"]) == 7, result["result"]["failures"]
            file = check(client.get("/api/v1/reports/demo?format=pdf"), 200)
            assert file.content.startswith(b"%PDF")
            print(f"Forecast and seven models completed in {time.perf_counter() - clock:.2f}s.")
        finally:
            check(client.delete("/api/v1/datasets/" + uploaded["id"], headers=headers), 200)
            check(client.post("/api/v1/auth/logout", headers=headers), 200)
        check(client.get("/api/v1/datasets"), 401)
    print(f"Smoke passed in {time.perf_counter() - started:.2f}s.")


if __name__ == "__main__":
    main()
