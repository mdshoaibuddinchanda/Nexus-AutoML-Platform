from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, datasets, experiments, projects, timeline, workspaces

# (Phase 1 Hack) We still create tables via Base.metadata for quick iteration,
# but we will migrate to Alembic in the next step.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="EvalHub Platform API",
    description="The core engine for the EvalHub Machine Learning Benchmarking Platform. Evaluates multiple algorithms across folds securely and reproducibly.",
    version="1.0.0",
    contact={
        "name": "EvalHub Engineering",
        "url": "https://evalhub.vercel.app",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1_prefix = "/api/v1"

app.include_router(auth.router, prefix=api_v1_prefix)
app.include_router(workspaces.router, prefix=api_v1_prefix)
app.include_router(projects.router, prefix=api_v1_prefix)
app.include_router(datasets.router, prefix=api_v1_prefix)
app.include_router(experiments.router, prefix=api_v1_prefix)
app.include_router(timeline.router, prefix=api_v1_prefix)


@app.get("/health")
def health_check():
    return {"status": "ok"}
