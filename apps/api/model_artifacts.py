"""Store application-generated XGBoost artifacts outside the database."""
import hashlib
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from storage import ROOT


def artifact_path(key):
    if not re.fullmatch(r"[a-f0-9]{32}", key):
        raise ValueError("Invalid run identifier.")
    return ROOT / "models" / f"{key}.ubj"


def save_model(key, body):
    import xgboost

    path = artifact_path(key)
    path.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(body)
    staging = Path(temporary.name)
    try:
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)
    return {"format": "xgboost-ubj", "version": xgboost.__version__,
            "sha256": hashlib.sha256(body).hexdigest(), "size": len(body),
            "training_parameters": {"n_estimators": 60, "max_depth": 3, "seed": 42}}


def verify_model(key, metadata):
    from xgboost import Booster

    path = artifact_path(key)
    if metadata.get("format") != "xgboost-ubj" or not 0 < metadata.get("size", 0) <= 5_000_000:
        raise ValueError("Invalid model metadata.")
    if path.stat().st_size != metadata["size"]:
        raise ValueError("Artifact size does not match the forecast record.")
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != metadata["sha256"]:
        raise ValueError("Artifact checksum does not match the forecast record.")
    model = Booster()
    model.load_model(bytearray(body))
    return {"format": metadata["format"], "sha256": metadata["sha256"],
            "features": model.num_features(), "rounds": model.num_boosted_rounds()}
