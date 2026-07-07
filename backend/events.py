import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Dict, List

logger = logging.getLogger(__name__)

# --- Domain Events ---


@dataclass(kw_only=True)
class DomainEvent:
    timestamp: datetime = datetime.utcnow()


@dataclass(kw_only=True)
class ExperimentStarted(DomainEvent):
    experiment_id: int
    algorithms: List[str]


@dataclass(kw_only=True)
class TaskFinished(DomainEvent):
    experiment_id: int
    task_name: str
    status: str
    duration_sec: float
    error: str = None


@dataclass(kw_only=True)
class FoldCompleted(DomainEvent):
    experiment_id: int
    run_id: int
    fold_index: int
    metrics: Dict[str, float]


@dataclass(kw_only=True)
class ModelRegistered(DomainEvent):
    experiment_id: int
    model_uri: str
    version: int


@dataclass(kw_only=True)
class ReportGenerated(DomainEvent):
    experiment_id: int
    report_uri: str


# --- Event Bus ---


class EventBus:
    def __init__(self):
        self._subscribers: Dict[type, List[Callable]] = {}

    def subscribe(self, event_type: type, callback: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def publish(self, event: DomainEvent):
        event_type = type(event)
        if event_type in self._subscribers:
            for callback in self._subscribers[event_type]:
                try:
                    callback(event)
                except Exception as e:
                    logger.error(f"Subscriber error on {event_type.__name__}: {e}")


bus = EventBus()

# --- Example Subscribers ---


def mlflow_fold_subscriber(event: FoldCompleted):
    """Listens to FoldCompleted and logs metrics to MLflow."""
    # MLflow logic here
    pass


def timeline_task_subscriber(event: TaskFinished):
    """Listens to TaskFinished and writes strictly to Timeline DB."""
    # Timeline logic here
    pass


bus.subscribe(FoldCompleted, mlflow_fold_subscriber)
bus.subscribe(TaskFinished, timeline_task_subscriber)
