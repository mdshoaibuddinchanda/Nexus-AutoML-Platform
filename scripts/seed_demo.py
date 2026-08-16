"""Create a safe local demo user and a real Iris dataset.

This script is intentionally development-only.  It never creates an admin user
and the password can be supplied with NEXUS_DEMO_PASSWORD.
"""

from __future__ import annotations

import hashlib
import os

from sklearn.datasets import load_iris

from backend import auth, models
from backend.config import settings
from backend.database import Base, SessionLocal, engine
from backend.routers.datasets import compute_advanced_profile


def seed_demo_data() -> None:
    if settings.ENVIRONMENT.lower() in {"production", "prod"}:
        raise RuntimeError("Demo seeding is disabled in production")

    Base.metadata.create_all(bind=engine)
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.username == "demo").first()
        if user is None:
            user = models.User(
                username="demo",
                hashed_password=auth.get_password_hash(os.getenv("NEXUS_DEMO_PASSWORD", "ChangeMeDemo!123")),
            )
            db.add(user)
            db.flush()

        workspace = (
            db.query(models.Workspace)
            .filter(models.Workspace.owner_id == user.id, models.Workspace.name == "Demo Workspace")
            .first()
        )
        if workspace is None:
            workspace = models.Workspace(name="Demo Workspace", owner_id=user.id)
            db.add(workspace)
            db.flush()

        project = (
            db.query(models.Project)
            .filter(
                models.Project.workspace_id == workspace.id,
                models.Project.name == "Iris Classification",
            )
            .first()
        )
        if project is None:
            project = models.Project(name="Iris Classification", workspace_id=workspace.id)
            db.add(project)
            db.flush()

        dataset = (
            db.query(models.Dataset)
            .filter(models.Dataset.project_id == project.id, models.Dataset.name == "Iris")
            .first()
        )
        if dataset is None:
            dataframe = load_iris(as_frame=True).frame
            dataframe = dataframe.rename(columns={"target": "species"})
            path = settings.UPLOAD_DIR / "demo-iris.csv"
            dataframe.to_csv(path, index=False)
            payload = path.read_bytes()
            sha256 = hashlib.sha256(payload).hexdigest()
            dataset = models.Dataset(name="Iris", project_id=project.id)
            db.add(dataset)
            db.flush()
            version = models.DatasetVersion(
                dataset_id=dataset.id,
                version=1,
                filename=path.name,
                original_name="iris.csv",
                filepath=str(path.resolve()),
                sha256=sha256,
                media_type="text/csv",
                size_bytes=len(payload),
                row_count=len(dataframe),
                column_count=len(dataframe.columns),
                target_column="species",
            )
            db.add(version)
            db.flush()
            db.add(
                models.DatasetProfile(dataset_version_id=version.id, **compute_advanced_profile(dataframe, "species"))
            )

        db.commit()
        print("Demo data ready.")
        print("Username: demo")
        print("Password: value of NEXUS_DEMO_PASSWORD (default ChangeMeDemo!123)")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
