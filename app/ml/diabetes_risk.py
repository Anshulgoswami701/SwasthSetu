from __future__ import annotations

from sklearn.feature_extraction import DictVectorizer
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

API_TO_DATASET_FEATURE = {
    "polyuria": "Polyuria",
    "polydipsia": "Polydipsia",
    "sudden_weight_loss": "sudden weight loss",
    "weakness": "weakness",
    "polyphagia": "Polyphagia",
    "genital_thrush": "Genital thrush",
    "visual_blurring": "visual blurring",
    "itching": "Itching",
    "irritability": "Irritability",
    "delayed_healing": "delayed healing",
    "partial_paresis": "partial paresis",
    "muscle_stiffness": "muscle stiffness",
    "alopecia": "Alopecia",
    "obesity": "Obesity",
}

API_FEATURES = ("age", *API_TO_DATASET_FEATURE)
DATASET_FEATURES = ("Age", *API_TO_DATASET_FEATURE.values())
POSITIVE_CLASS = "Positive"
DATASET_NAME = "Early Stage Diabetes Risk Prediction"
DATASET_DOI = "10.24432/C5VG8H"
DATASET_URL = (
    "https://archive.ics.uci.edu/dataset/529/"
    "early+stage+diabetes+risk+prediction+dataset"
)


def build_model() -> Pipeline:
    classifier = XGBClassifier(
        n_estimators=100,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        eval_metric="logloss",
        random_state=42,
        n_jobs=1,
        tree_method="hist",
    )
    return Pipeline(
        [
            ("features", DictVectorizer(sparse=True)),
            ("classifier", classifier),
        ]
    )
