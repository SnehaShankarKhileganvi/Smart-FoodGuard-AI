import pandas as pd
import joblib

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


def train_classifier():

    data = pd.read_csv("data/statement_dataset.csv")

    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
        ("classifier", LogisticRegression(max_iter=1000))
    ])

    model.fit(data["text"], data["label"])

    joblib.dump(model, "models/statement_classifier.pkl")

    return model


def predict_statement(text, model):

    prediction = model.predict([text])

    return prediction[0]
