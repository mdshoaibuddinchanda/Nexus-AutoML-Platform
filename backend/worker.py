import os
import time
from functools import wraps

import mlflow
import numpy as np
import psutil
from celery import Celery, chain, chord
from celery.utils.log import get_task_logger
from sqlalchemy.sql import func
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.preprocessing import LabelEncoder
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neural_network import MLPClassifier
import shap
import matplotlib.pyplot as plt
from scipy.stats import wilcoxon
import uuid

from backend import database, models
from backend.config import settings

celery_app = Celery("evalhub_worker", broker="sqla+sqlite:///celery_broker.db", backend="db+sqlite:///celery_backend.db")

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

logger = get_task_logger(__name__)

mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)


def workflow_task(name):
    """Decorator to automatically manage TaskLog and Error Recovery."""

    def decorator(func_to_wrap):
        @celery_app.task(
            bind=True,
            name=name,
            autoretry_for=(ConnectionError,),
            max_retries=3,
            retry_backoff=True,
        )
        @wraps(func_to_wrap)
        def wrapper(self, *args, **kwargs):
            # Parse experiment_id from kwargs or first arg (assumes standard signature)
            experiment_id = kwargs.get("experiment_id")
            if (
                not experiment_id
                and args
                and isinstance(args[0], dict)
                and "experiment_id" in args[0]
            ):
                experiment_id = args[0]["experiment_id"]
            elif not experiment_id and args and isinstance(args[0], int):
                experiment_id = args[0]

            db = database.SessionLocal()
            task_log = None
            start_time = time.time()
            if experiment_id:
                task_log = models.TaskLog(
                    experiment_id=experiment_id,
                    celery_task_id=self.request.id,
                    name=name,
                    status="RUNNING",
                    started_at=func.now(),
                )
                db.add(task_log)
                db.commit()
                db.refresh(task_log)

            try:
                # Execute actual task
                result = func_to_wrap(self, *args, **kwargs)

                if task_log:
                    task_log.status = "COMPLETED"
                    task_log.duration_sec = time.time() - start_time
                    task_log.memory_peak_mb = psutil.Process(os.getpid()).memory_info().rss / (
                        1024 * 1024
                    )
                    task_log.completed_at = func.now()
                    db.commit()

                return result
            except Exception as e:
                if task_log:
                    task_log.status = "FAILED"
                    task_log.logs = {"error": str(e)}
                    task_log.duration_sec = time.time() - start_time
                    task_log.completed_at = func.now()

                    # Mark experiment as failed
                    exp = (
                        db.query(models.Experiment)
                        .filter(models.Experiment.id == experiment_id)
                        .first()
                    )
                    if exp:
                        exp.state = models.ExperimentState.FAILED
                        exp.completed_at = func.now()
                    db.commit()
                raise e
            finally:
                db.close()

        return wrapper

    return decorator


def update_experiment_state(experiment_id: int, state: models.ExperimentState):
    db = database.SessionLocal()
    try:
        exp = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
        if exp:
            exp.state = state
            db.commit()
    finally:
        db.close()


# ---------------------------------------------------------
# Phase 3A Task Graph
# ---------------------------------------------------------


@workflow_task("task_validate_data")
def task_validate_data(self, experiment_id: int, pipeline_ids: list):
    update_experiment_state(experiment_id, models.ExperimentState.DATA_VALIDATION)
    # Simulate DB load and check
    return {"experiment_id": experiment_id, "pipeline_ids": pipeline_ids}


@workflow_task("task_engineer_features")
def task_engineer_features(self, prev_result: dict):
    experiment_id = prev_result["experiment_id"]
    update_experiment_state(experiment_id, models.ExperimentState.FEATURE_ENGINEERING)
    # TODO: Implement Feature Caching Logic via md5 hash
    return prev_result


@workflow_task("task_train_pipeline_fold")
def task_train_pipeline_fold(self, run_id: int, fold_index: int, experiment_id: int, train_idx: list, test_idx: list):
    """Real MLflow + Sklearn training logic."""
    db = database.SessionLocal()
    try:
        run = db.query(models.Run).filter(models.Run.id == run_id).first()
        exp = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
        dv = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == exp.dataset_version_id).first()
        
        # Load real data
        df = pd.read_csv(dv.filepath)
        target = exp.target_column
        
        X = df.drop(columns=[target])
        y = df[target]
        
        # Handle Categorical features
        X = pd.get_dummies(X)
        le = LabelEncoder()
        y = le.fit_transform(y)
        
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        # MLflow tracking
        mlflow.set_experiment(exp.name)
        with mlflow.start_run(run_name=f"Run_{run_id}_Fold_{fold_index}") as ml_run:
            mlflow.set_tags({"python_version": "3.12", "random_seed": "42"})
            params = run.hyperparameters
            mlflow.log_params(params)

            # Train actual model
            algo_name = db.query(models.Pipeline).filter(models.Pipeline.id == run.pipeline_id).first().algorithm_name
            if algo_name == "LightGBM":
                clf = LGBMClassifier(**params, random_state=42)
            elif algo_name == "XGBoost":
                clf = XGBClassifier(**params, random_state=42, eval_metric="logloss")
            elif algo_name == "RandomForest":
                clf = RandomForestClassifier(**params, random_state=42)
            elif algo_name == "SVC":
                clf = SVC(**params, random_state=42, probability=True)
            elif algo_name == "LogisticRegression":
                clf = LogisticRegression(**params, random_state=42, max_iter=1000)
            elif algo_name == "DecisionTree":
                clf = DecisionTreeClassifier(**params, random_state=42)
            elif algo_name == "KNeighbors":
                clf = KNeighborsClassifier(**params)
            elif algo_name == "AdaBoost":
                clf = AdaBoostClassifier(**params, random_state=42)
            elif algo_name == "GradientBoosting":
                clf = GradientBoostingClassifier(**params, random_state=42)
            elif algo_name == "ExtraTrees":
                clf = ExtraTreesClassifier(**params, random_state=42)
            elif algo_name == "GaussianNB":
                clf = GaussianNB(**params)
            elif algo_name == "MLP":
                clf = MLPClassifier(**params, random_state=42, max_iter=1000)
            else:
                clf = RandomForestClassifier(random_state=42)
                
            clf.fit(X_train, y_train)
            preds = clf.predict(X_test)
            
            # Predict Proba for ROC-AUC if applicable
            try:
                preds_proba = clf.predict_proba(X_test)
                if len(le.classes_) == 2:
                    roc_auc = roc_auc_score(y_test, preds_proba[:, 1])
                else:
                    roc_auc = roc_auc_score(y_test, preds_proba, multi_class="ovr")
            except Exception:
                roc_auc = 0.5
                
            accuracy = accuracy_score(y_test, preds)
            f1 = f1_score(y_test, preds, average="weighted")

            mlflow.log_metrics({"accuracy": accuracy, "f1": f1, "roc_auc": roc_auc})

            fold = models.Fold(
                run_id=run.id,
                fold_index=fold_index,
                metrics={"accuracy": accuracy, "f1": f1, "roc_auc": roc_auc},
            )
            db.add(fold)
            db.commit()

            return {
                "run_id": run_id,
                "fold_index": fold_index,
                "accuracy": accuracy,
                "mlflow_id": ml_run.info.run_id,
            }
    finally:
        db.close()

@workflow_task("task_aggregate_folds")
def task_aggregate_folds(self, fold_results: list, experiment_id: int):
    update_experiment_state(experiment_id, models.ExperimentState.EVALUATION)
    
    db = database.SessionLocal()
    try:
        # Group by run_id
        run_metrics = {}
        for res in fold_results:
            rid = res["run_id"]
            if rid not in run_metrics:
                run_metrics[rid] = {"acc": [], "f1": []}
            run_metrics[rid]["acc"].append(res["accuracy"])
            run_metrics[rid]["f1"].append(res["f1"])
            
        for rid, metrics in run_metrics.items():
            run = db.query(models.Run).filter(models.Run.id == rid).first()
            if run:
                run.mean_accuracy = float(np.mean(metrics["acc"]))
                run.mean_f1 = float(np.mean(metrics["f1"]))
        db.commit()
    finally:
        db.close()
        
    return {"experiment_id": experiment_id}

@workflow_task("task_compute_intelligence")
def task_compute_intelligence(self, prev_result: dict):
    experiment_id = prev_result["experiment_id"]
    update_experiment_state(experiment_id, models.ExperimentState.EXPLAINABILITY)
    
    db = database.SessionLocal()
    try:
        exp = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
        dv = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == exp.dataset_version_id).first()
        pipelines = db.query(models.Pipeline).filter(models.Pipeline.experiment_id == experiment_id).all()
        
        # 1. Statistical Testing (Wilcoxon) if >1 pipeline
        if len(pipelines) >= 2:
            runs_p1 = db.query(models.Run).filter(models.Run.pipeline_id == pipelines[0].id).all()
            runs_p2 = db.query(models.Run).filter(models.Run.pipeline_id == pipelines[1].id).all()
            
            if runs_p1 and runs_p2:
                best_r1 = max(runs_p1, key=lambda r: r.mean_accuracy or 0)
                best_r2 = max(runs_p2, key=lambda r: r.mean_accuracy or 0)
                
                folds1 = [f.metrics["accuracy"] for f in best_r1.folds]
                folds2 = [f.metrics["accuracy"] for f in best_r2.folds]
                
                if len(folds1) == len(folds2) and len(folds1) > 1:
                    stat, p_value = wilcoxon(folds1, folds2)
                    mlflow.set_experiment(exp.name)
                    with mlflow.start_run(run_name="Statistical_Test"):
                        mlflow.log_metrics({"wilcoxon_stat": stat, "wilcoxon_p_value": p_value})
        
        # 2. SHAP Explainability for the best run overall
        all_runs = db.query(models.Run).join(models.Pipeline).filter(models.Pipeline.experiment_id == experiment_id).all()
        if all_runs:
            best_run = max(all_runs, key=lambda r: r.mean_accuracy or 0)
            algo_name = best_run.pipeline.algorithm_name
            
            df = pd.read_csv(dv.filepath)
            X = df.drop(columns=[exp.target_column])
            X = pd.get_dummies(X)
            y = LabelEncoder().fit_transform(df[exp.target_column])
            
            if algo_name == "LightGBM":
                clf = LGBMClassifier(**best_run.hyperparameters, random_state=42)
            else:
                clf = XGBClassifier(**best_run.hyperparameters, random_state=42, use_label_encoder=False, eval_metric="logloss")
            
            clf.fit(X, y)
            
            # Sample for SHAP
            X_sample = X.sample(n=min(100, len(X)), random_state=42)
            explainer = shap.TreeExplainer(clf)
            shap_values = explainer.shap_values(X_sample)
            
            plt.figure(figsize=(10, 6))
            shap.summary_plot(shap_values, X_sample, show=False)
            
            plot_filename = f"shap_{experiment_id}_{uuid.uuid4().hex[:8]}.png"
            plot_path = os.path.join(settings.UPLOAD_DIR, plot_filename)
            plt.savefig(plot_path, bbox_inches="tight")
            plt.close()
            
            artifact = models.Artifact(
                type="shap_plot",
                uri=plot_path,
                hash=plot_filename,
                experiment_id=experiment_id,
                run_id=best_run.id
            )
            db.add(artifact)
            db.commit()
    finally:
        db.close()
        
    return {"experiment_id": experiment_id}


@workflow_task("task_cross_validate_and_search")
def task_cross_validate_and_search(self, prev_result: dict):
    experiment_id = prev_result["experiment_id"]
    pipeline_ids = prev_result["pipeline_ids"]
    update_experiment_state(experiment_id, models.ExperimentState.HYPERPARAMETER_SEARCH)

    db = database.SessionLocal()
    try:
        exp = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
        dv = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == exp.dataset_version_id).first()
        
        # Load dataset to generate K-Folds precisely
        df = pd.read_csv(dv.filepath)
        X = df.drop(columns=[exp.target_column])
        y = df[exp.target_column]
        
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        folds = list(skf.split(X, y))
        
        fold_tasks = []
        for pid in pipeline_ids:
            algo_name = db.query(models.Pipeline).filter(models.Pipeline.id == pid).first().algorithm_name
            hp = {}
            if algo_name == "LightGBM": hp = {"n_estimators": 100, "learning_rate": 0.05, "verbose": -1}
            elif algo_name == "XGBoost": hp = {"n_estimators": 100, "max_depth": 5, "learning_rate": 0.1}
            elif algo_name == "RandomForest": hp = {"n_estimators": 100, "max_depth": 10}
            elif algo_name == "SVC": hp = {"C": 1.0, "kernel": "rbf"}
            elif algo_name == "LogisticRegression": hp = {"C": 1.0}
            elif algo_name == "DecisionTree": hp = {"max_depth": 10}
            elif algo_name == "KNeighbors": hp = {"n_neighbors": 5}
            elif algo_name == "AdaBoost": hp = {"n_estimators": 50, "learning_rate": 1.0}
            elif algo_name == "GradientBoosting": hp = {"n_estimators": 100, "learning_rate": 0.1}
            elif algo_name == "ExtraTrees": hp = {"n_estimators": 100, "max_depth": 10}
            elif algo_name == "GaussianNB": hp = {}
            elif algo_name == "MLP": hp = {"hidden_layer_sizes": (100,), "learning_rate_init": 0.001}
                
            run = models.Run(pipeline_id=pid, hyperparameters=hp)
            db.add(run)
            db.commit()
            db.refresh(run)

            # 5-Fold CV using real indices
            for i, (train_idx, test_idx) in enumerate(folds, 1):
                fold_tasks.append(
                    task_train_pipeline_fold.s(
                        run_id=run.id, 
                        fold_index=i, 
                        experiment_id=experiment_id,
                        train_idx=train_idx.tolist(),
                        test_idx=test_idx.tolist()
                    )
                )

        callback = chain(
            task_aggregate_folds.s(experiment_id=experiment_id),
            task_compute_intelligence.s(),
            task_finalize_experiment.s(experiment_id=experiment_id),
        )
        chord(fold_tasks)(callback)
    finally:
        db.close()

    return {"status": "Chord spawned"}


@workflow_task("task_finalize_experiment")
def task_finalize_experiment(self, prev_result: dict, experiment_id: int = None):
    exp_id = prev_result.get("experiment_id", experiment_id)
    update_experiment_state(exp_id, models.ExperimentState.COMPLETED)

    db = database.SessionLocal()
    try:
        exp = db.query(models.Experiment).filter(models.Experiment.id == exp_id).first()
        if exp:
            exp.completed_at = func.now()
            db.commit()
    finally:
        db.close()
    return {"status": "success"}
