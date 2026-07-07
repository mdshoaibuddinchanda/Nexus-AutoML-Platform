import os

import mlflow
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier


def run_automl_pipeline(run_name: str, filepath: str, target_column: str):
    # Setup MLflow Tracking URI
    mlflow_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    mlflow.set_tracking_uri(mlflow_uri)
    mlflow.set_experiment("RobustML_AutoML_Benchmarks")

    # Load data
    df = pd.read_csv(filepath)
    if target_column not in df.columns:
        raise ValueError(f"Target column {target_column} not found in dataset.")

    # Drop NaNs in target
    df = df.dropna(subset=[target_column])

    X = df.drop(columns=[target_column])
    y = df[target_column]

    # Simple auto-detection of features
    numeric_features = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
    categorical_features = X.select_dtypes(include=["object", "category"]).columns.tolist()

    # Create preprocessing pipelines
    numeric_transformer = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Models to benchmark
    models = {
        "RandomForest": RandomForestClassifier(n_estimators=100, random_state=42),
        "XGBoost": XGBClassifier(use_label_encoder=False, eval_metric="logloss", random_state=42),
    }

    best_f1 = 0.0
    best_metrics = {}

    for model_name, model in models.items():
        with mlflow.start_run(run_name=f"{run_name}_{model_name}", nested=True):
            pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])

            # Train
            pipeline.fit(X_train, y_train)

            # Evaluate
            preds = pipeline.predict(X_test)

            # Assuming classification, could make this smarter for regression
            # For simplicity, assuming multi-class or binary classification
            acc = accuracy_score(y_test, preds)

            try:
                f1 = f1_score(y_test, preds, average="weighted")
            except ValueError:
                # Fallback if classes are weird
                f1 = acc

            metrics = {"accuracy": acc, "f1_score": f1}
            mlflow.log_metrics(metrics)
            mlflow.sklearn.log_model(pipeline, artifact_path="model")

            if f1 > best_f1:
                best_f1 = f1
                best_metrics = metrics
                # Could register best model to model registry here

    return best_metrics
