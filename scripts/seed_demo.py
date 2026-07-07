from backend import models
from backend.database import SessionLocal, engine

# Force create tables if alembic hasn't run yet (for demo simplicity)
models.Base.metadata.create_all(bind=engine)


def seed_demo_data():
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(models.Workspace).filter(models.Workspace.name == "Demo Workspace").first():
            print("Demo data already exists.")
            return

        print("Seeding Demo Data...")

        # 1. Create Demo User & Workspace
        user = models.User(username="demo_user", hashed_password="hashed_demo_password")
        db.add(user)
        db.commit()
        db.refresh(user)

        workspace = models.Workspace(name="Demo Workspace", owner_id=user.id)
        db.add(workspace)
        db.commit()
        db.refresh(workspace)

        project = models.Project(name="Iris Classification", workspace_id=workspace.id)
        db.add(project)
        db.commit()
        db.refresh(project)

        # 2. Mock Dataset Profile (Iris)
        dataset = models.Dataset(name="iris.csv", project_id=project.id)
        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        version = models.DatasetVersion(
            dataset_id=dataset.id,
            version=1,
            original_name="iris.csv",
            filename="demo_iris.csv",
            filepath="/dev/null",
            size_bytes=3800,
        )
        db.add(version)
        db.commit()
        db.refresh(version)

        profile = models.DatasetProfile(
            dataset_version_id=version.id,
            general_stats={"rows": 150, "columns": 5, "memory_usage_mb": 0.01},
            schema_stats={"numeric": 4, "categorical": 1, "datetime": 0, "boolean": 0},
            quality_stats={
                "missing_pct": 0,
                "duplicates": 1,
                "constant_columns": [],
                "high_cardinality": [],
            },
            target_stats={"class_balance": {"setosa": 0.33, "versicolor": 0.33, "virginica": 0.33}},
            descriptive_stats={"sepal_length": {"mean": 5.84, "std": 0.82}},
            warnings=[],
        )
        db.add(profile)
        db.commit()

        # 3. Pre-computed Experiment (Demo Mode)
        exp = models.Experiment(
            name="Iris Baseline Benchmark",
            project_id=project.id,
            dataset_version_id=version.id,
            target_column="species",
            state=models.ExperimentState.COMPLETED,
        )
        db.add(exp)
        db.commit()
        db.refresh(exp)

        # Pipeline 1: LightGBM
        p1 = models.Pipeline(experiment_id=exp.id, algorithm_name="LightGBM")
        db.add(p1)
        db.commit()
        db.refresh(p1)

        run1 = models.Run(
            pipeline_id=p1.id, hyperparameters={"learning_rate": 0.05, "n_estimators": 100}
        )
        db.add(run1)
        db.commit()
        db.refresh(run1)

        for i in range(1, 6):  # 5 folds
            fold = models.Fold(run_id=run1.id, fold_index=i, metrics={"accuracy": 0.96, "f1": 0.95})
            db.add(fold)

        # Pipeline 2: XGBoost
        p2 = models.Pipeline(experiment_id=exp.id, algorithm_name="XGBoost")
        db.add(p2)
        db.commit()
        db.refresh(p2)

        run2 = models.Run(pipeline_id=p2.id, hyperparameters={"eta": 0.01, "max_depth": 3})
        db.add(run2)
        db.commit()
        db.refresh(run2)

        for i in range(1, 6):  # 5 folds
            fold = models.Fold(run_id=run2.id, fold_index=i, metrics={"accuracy": 0.94, "f1": 0.93})
            db.add(fold)

        db.commit()
        print("Demo seeding complete! EvalHub is ready for presentation.")

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
