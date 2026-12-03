from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import joblib
import sklearn
import xgboost
from sklearn.metrics import (
    balanced_accuracy_score,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from app.ml.diabetes_risk import (
    DATASET_DOI,
    DATASET_FEATURES,
    DATASET_NAME,
    DATASET_URL,
    POSITIVE_CLASS,
    build_model,
)

DEFAULT_ARTIFACT = (
    Path(__file__).parent / "artifacts" / "diabetes_risk.joblib"
)
RANDOM_STATE = 42
TEST_SIZE = 0.2


def load_dataset(
    path: Path,
) -> tuple[list[dict[str, int | str]], list[int]]:
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError("The dataset CSV must have a header row.")
        required_fields = {*DATASET_FEATURES, "class"}
        missing_fields = required_fields - set(reader.fieldnames)
        if missing_fields:
            raise ValueError(
                "The dataset is missing required columns: "
                + ", ".join(sorted(missing_fields))
            )

        features: list[dict[str, int | str]] = []
        targets: list[int] = []
        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(
                    f"Unexpected extra values on CSV line {line_number}."
                )
            age_value = row["Age"]
            if not isinstance(age_value, str):
                raise ValueError(f"Missing Age value on CSV line {line_number}.")
            try:
                age = int(age_value)
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid Age value on CSV line {line_number}."
                ) from error
            if not 16 <= age <= 90:
                raise ValueError(
                    f"Age on CSV line {line_number} is outside 16 to 90."
                )
            raw_values = [row[column] for column in DATASET_FEATURES[1:]]
            values: list[str] = []
            for value in raw_values:
                if not isinstance(value, str):
                    raise ValueError(
                        f"Missing symptom value on CSV line {line_number}."
                    )
                values.append(value.strip())
            if any(value not in {"Yes", "No"} for value in values):
                raise ValueError(
                    f"Invalid symptom value on CSV line {line_number}."
                )
            label_value = row["class"]
            if not isinstance(label_value, str):
                raise ValueError(
                    f"Missing class label on CSV line {line_number}."
                )
            label = label_value.strip()
            if label not in {POSITIVE_CLASS, "Negative"}:
                raise ValueError(
                    f"Invalid class label on CSV line {line_number}."
                )
            features.append(
                {
                    DATASET_FEATURES[0]: age,
                    **dict(zip(DATASET_FEATURES[1:], values, strict=True)),
                }
            )
            targets.append(int(label == POSITIVE_CLASS))

    if len(features) < 10 or len(set(targets)) != 2:
        raise ValueError("The dataset must contain both classes and at least 10 rows.")
    return features, targets


def train_and_evaluate(
    *,
    data_path: Path,
    output_path: Path = DEFAULT_ARTIFACT,
) -> dict[str, Any]:
    features, targets = load_dataset(data_path)
    train_features, test_features, train_targets, test_targets = (
        train_test_split(
            features,
            targets,
            test_size=TEST_SIZE,
            random_state=RANDOM_STATE,
            stratify=targets,
        )
    )
    model = build_model()
    model.fit(train_features, train_targets)
    predictions = model.predict(test_features)
    positive_scores = model.predict_proba(test_features)[:, 1]
    true_negative, false_positive, false_negative, true_positive = (
        int(value)
        for value in confusion_matrix(
            test_targets,
            predictions,
            labels=[0, 1],
        ).ravel()
    )
    evaluation = {
        "test_size": TEST_SIZE,
        "random_state": RANDOM_STATE,
        "threshold": 0.5,
        "balanced_accuracy": round(
            float(balanced_accuracy_score(test_targets, predictions)),
            4,
        ),
        "precision_positive": round(
            float(precision_score(test_targets, predictions, zero_division=0)),
            4,
        ),
        "recall_positive": round(
            float(recall_score(test_targets, predictions, zero_division=0)),
            4,
        ),
        "specificity_negative": round(
            true_negative / (true_negative + false_positive), 4
        ),
        "roc_auc": round(
            float(roc_auc_score(test_targets, positive_scores)),
            4,
        ),
        "confusion_matrix": {
            "true_negative": true_negative,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "true_positive": true_positive,
        },
    }
    model.fit(features, targets)
    metadata = {
        "artifact_version": 1,
        "dataset": DATASET_NAME,
        "dataset_doi": DATASET_DOI,
        "dataset_url": DATASET_URL,
        "dataset_license": "CC BY 4.0",
        "samples_total": len(features),
        "evaluation_train_samples": len(train_features),
        "evaluation_test_samples": len(test_features),
        "model_fit_samples": len(features),
        "positive_class": POSITIVE_CLASS,
        "features": list(DATASET_FEATURES),
        "excluded_feature": "Gender",
        "evaluation": evaluation,
        "limitations": [
            "Small 2020 survey from one hospital in Sylhet, Bangladesh.",
            "The survey label is not a validated clinical diagnosis.",
            "The held-out sample is small and not an independent external validation.",
            "Scores are not calibrated probabilities and must not guide treatment.",
        ],
        "versions": {
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": model, "metadata": metadata},
        output_path,
        compress=3,
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train and evaluate the SwasthSetu diabetes screening model."
    )
    parser.add_argument(
        "--data",
        required=True,
        type=Path,
        help="Path to the UCI diabetes_data_upload.csv file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_ARTIFACT,
        help=f"Model artifact destination (default: {DEFAULT_ARTIFACT}).",
    )
    arguments = parser.parse_args()
    metadata = train_and_evaluate(
        data_path=arguments.data,
        output_path=arguments.output,
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
