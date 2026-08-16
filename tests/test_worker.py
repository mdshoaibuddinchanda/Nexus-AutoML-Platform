import pandas as pd
import pytest
from sklearn.datasets import load_iris

from backend import models
from backend.algorithms import DEFAULT_PARAMETERS, SUPPORTED_ALGORITHMS
from backend.config import settings
from backend.worker import (
    _build_estimator,
    _calculate_metrics,
    _encode_target,
    _make_pipeline,
    _write_artifact,
)


@pytest.mark.parametrize("algorithm", sorted(SUPPORTED_ALGORITHMS))
def test_every_supported_model_fits_and_predicts(algorithm):
    iris = load_iris(as_frame=True)
    features = iris.data.copy()
    features["region"] = [["north", "south", "west"][index % 3] for index in range(len(features))]
    target = iris.target
    parameters = dict(DEFAULT_PARAMETERS[algorithm])
    if "n_estimators" in parameters:
        parameters["n_estimators"] = 10
    pipeline = _make_pipeline(features, algorithm, parameters, seed=7)
    pipeline.fit(features, target)
    predictions = pipeline.predict(features)
    metrics = _calculate_metrics(pipeline, features, target)
    assert len(predictions) == len(target)
    assert 0 <= metrics["accuracy"] <= 1


def test_pipeline_supports_numeric_and_categorical_features():
    features = pd.DataFrame({"age": [20, 21, 22, 23], "city": ["A", "B", "A", "B"]})
    target = pd.Series([0, 1, 0, 1])
    pipeline = _make_pipeline(features, "LogisticRegression", {"max_iter": 100}, seed=7)
    pipeline.fit(features, target)
    metrics = _calculate_metrics(pipeline, features, target)
    assert set(metrics) >= {"accuracy", "f1", "precision", "recall", "roc_auc"}


def test_target_encoding_supports_string_classes():
    encoded, classes = _encode_target(pd.Series(["yes", "no", "yes"]))
    assert classes == ["no", "yes"]
    assert encoded.tolist() == [1, 0, 1]


def test_target_encoding_rejects_missing_classes():
    with pytest.raises(ValueError, match="missing"):
        _encode_target(pd.Series(["yes", None]))


def test_pipeline_rejects_empty_features():
    with pytest.raises(ValueError, match="no usable"):
        _make_pipeline(pd.DataFrame(index=range(2)), "LogisticRegression", {}, seed=7)


def test_artifact_writer_hashes_and_persists(db_session, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "ARTIFACT_DIR", tmp_path)
    artifact = _write_artifact(
        db_session,
        experiment_id=1,
        run_id=None,
        filename="metrics.json",
        payload=b'{"accuracy": 1}',
        content_type="application/json",
        artifact_type="metrics",
    )
    assert artifact.hash
    assert (tmp_path / "metrics.json").read_bytes() == b'{"accuracy": 1}'
    assert db_session.query(models.Artifact).filter_by(id=artifact.id).one().filename == "metrics.json"


def test_unknown_algorithm_is_rejected():
    with pytest.raises(ValueError, match="Unsupported algorithm"):
        _build_estimator("NotARealModel", {}, seed=7)
