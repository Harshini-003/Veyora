"""Export a self-contained snapshot from the deterministic synthetic dataset."""
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "apps" / "api"))


def main():
    with TemporaryDirectory(prefix="veyora-public-data-") as isolated:
        os.environ["VEYORA_DATA"] = isolated
        os.environ.pop("DATABASE_URL", None)
        os.environ.pop("MYSQL_HOST", None)
        from analytics import customer_segments
        from forecast import run
        from main import data, public_demo

        frame, metadata = data("demo")
        aggregate = public_demo()
        results = {
            "dataset_version": metadata["version"],
            "aggregate": aggregate,
            "by_product": {name: public_demo(name) for name in aggregate["products"]},
            "forecasts": {str(days): run(frame, days, True) for days in (7, 14)},
            "customers": customer_segments(frame),
        }
        for result in results["forecasts"].values():
            for model in result["models"]:
                model.pop("validation_seconds", None)
        output = root / "apps" / "web" / "public" / "demo" / "snapshot.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(results, sort_keys=False, separators=(",", ":"), allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")
        print(f"Exported {metadata['version']} to {output.relative_to(root)}")


if __name__ == "__main__":
    main()
