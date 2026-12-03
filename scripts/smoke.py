"""Exercise a running Veyora stack through the frontend proxy."""
import argparse
import subprocess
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
    parser.add_argument("--restart-review-api", action="store_true", help="Restart only the local veyora-smoke API container.")
    arguments = parser.parse_args()
    if arguments.restart_review_api and (arguments.web, arguments.api) != ("http://127.0.0.1:3015", "http://127.0.0.1:8015"):
        parser.error("Restart verification is restricted to the loopback review stack.")
    started = time.perf_counter()
    check(httpx.get(arguments.api + "/health/ready"), 200)
    with httpx.Client(base_url=arguments.web, timeout=30) as client:
        check(client.get("/"), 200)
        assert check(client.get("/api/v1/demo"), 200).json()["dataset"]["version"] == "synthetic-v1"
        account = {"email": f"smoke-{uuid.uuid4().hex}@example.test", "password": uuid.uuid4().hex}
        session = check(client.post("/api/v1/auth/register", json=account), 201).json()
        headers = {"X-CSRF-Token": session["csrf"]}
        clock = time.perf_counter()
        upload = check(client.post("/api/v1/ingestions?extension=csv", headers=headers,
                                   content=b"date,product,quantity\n2025-01-01,Atlas,2\n"), 202).json()
        if upload["state"] != "completed":
            with httpx.Client(base_url=arguments.web, timeout=30) as outsider:
                foreign = {"email": f"smoke-{uuid.uuid4().hex}@example.test", "password": uuid.uuid4().hex}
                check(outsider.post("/api/v1/auth/register", json=foreign), 201)
                check(outsider.get("/api/v1/ingestions/" + upload["id"]), 404)
            while time.perf_counter() - clock < 30:
                upload = check(client.get("/api/v1/ingestions/" + upload["id"]), 200).json()
                if upload["state"] in ("completed", "failed"):
                    break
                time.sleep(.25)
        assert upload["state"] == "completed", upload
        uploaded = upload["result"]
        print(f"Ingestion and ownership check completed in {time.perf_counter() - clock:.2f}s.")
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
            assert result["result"]["intervals"]["calibration_blocks"] >= 4
            verified = check(client.get("/api/v1/models/artifacts/" + job["id"] + "/verify"), 200).json()
            assert verified["features"] == 5
            if arguments.restart_review_api:
                subprocess.run(["docker", "restart", "veyora-smoke-api-1"], check=True, timeout=30)
                for _ in range(30):
                    try:
                        if httpx.get(arguments.api + "/health/ready", timeout=2).is_success:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(1)
                else:
                    raise RuntimeError("The review API did not recover after restart.")
                restored = check(client.get("/api/v1/models/artifacts/" + job["id"] + "/verify"), 200).json()
                assert restored == verified
                print("Artifact and authenticated ownership verified again after API restart.")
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
