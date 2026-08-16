"""Single source of truth for the supported classification algorithms."""

from typing import Any

ALGORITHM_CATALOG: dict[str, dict[str, Any]] = {
    "LogisticRegression": {
        "display_name": "Logistic Regression",
        "family": "linear",
        "description": "Interpretable regularized linear baseline.",
        "default_parameters": {"C": 1.0, "max_iter": 1000},
    },
    "RandomForest": {
        "display_name": "Random Forest",
        "family": "ensemble",
        "description": "Bagged decision trees with robust nonlinear performance.",
        "default_parameters": {"n_estimators": 150, "max_depth": 12},
    },
    "ExtraTrees": {
        "display_name": "Extra Trees",
        "family": "ensemble",
        "description": "Highly randomized tree ensemble for fast strong baselines.",
        "default_parameters": {"n_estimators": 150, "max_depth": 12},
    },
    "GradientBoosting": {
        "display_name": "Gradient Boosting",
        "family": "boosting",
        "description": "Sequential tree boosting for tabular classification.",
        "default_parameters": {"n_estimators": 100, "learning_rate": 0.1},
    },
    "DecisionTree": {
        "display_name": "Decision Tree",
        "family": "tree",
        "description": "Readable nonlinear tree baseline.",
        "default_parameters": {"max_depth": 10},
    },
    "AdaBoost": {
        "display_name": "AdaBoost",
        "family": "boosting",
        "description": "Adaptive boosting over weak learners.",
        "default_parameters": {"n_estimators": 75, "learning_rate": 0.8},
    },
    "SVC": {
        "display_name": "Support Vector Classifier",
        "family": "kernel",
        "description": "RBF-kernel classifier for nonlinear decision boundaries.",
        "default_parameters": {"C": 1.0, "kernel": "rbf"},
    },
    "KNeighbors": {
        "display_name": "K-Nearest Neighbors",
        "family": "instance-based",
        "description": "Distance-based local classifier.",
        "default_parameters": {"n_neighbors": 5},
    },
    "GaussianNB": {
        "display_name": "Gaussian Naive Bayes",
        "family": "probabilistic",
        "description": "Fast probabilistic baseline for continuous features.",
        "default_parameters": {},
    },
    "MLP": {
        "display_name": "Multilayer Perceptron",
        "family": "neural-network",
        "description": "Compact feed-forward neural-network classifier.",
        "default_parameters": {"hidden_layer_sizes": [64], "max_iter": 1000},
    },
    "LightGBM": {
        "display_name": "LightGBM",
        "family": "boosting",
        "description": "Histogram-based gradient boosting optimized for tabular data.",
        "default_parameters": {"n_estimators": 150, "learning_rate": 0.05, "verbosity": -1},
    },
    "XGBoost": {
        "display_name": "XGBoost",
        "family": "boosting",
        "description": "Regularized gradient-boosted decision trees.",
        "default_parameters": {"n_estimators": 150, "max_depth": 5, "learning_rate": 0.1},
    },
}

SUPPORTED_ALGORITHMS = frozenset(ALGORITHM_CATALOG)
DEFAULT_PARAMETERS: dict[str, dict[str, Any]] = {
    name: details["default_parameters"] for name, details in ALGORITHM_CATALOG.items()
}
