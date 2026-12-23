import os
import pandas as pd
import joblib

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

MODEL_PATH = "models/statement_classifier.pkl"
DATA_PATH = "data/statement_dataset.csv"


def train_classifier():

    data = pd.read_csv(DATA_PATH)

    X = data["text"].astype(str)
    y = data["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
        ("classifier", LogisticRegression(max_iter=1000))
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    os.makedirs("models", exist_ok=True)

    joblib.dump(model, MODEL_PATH)

    return {
        "accuracy": accuracy_score(y_test, predictions),
        "classification_report": classification_report(
            y_test,
            predictions,
            output_dict=True,
            zero_division=0
        ),
        "confusion_matrix": confusion_matrix(
            y_test,
            predictions
        ).tolist()
    }


def load_classifier():

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            "Model not found. Please train the model first."
        )

    return joblib.load(MODEL_PATH)


def predict_statement(model, text):

    prediction = model.predict([text])

    return prediction[0]
