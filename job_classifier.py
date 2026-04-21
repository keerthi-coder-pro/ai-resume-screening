import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


def train_model(dataset):

    X = dataset["Skills"]
    y = dataset["Job Role"]

    vectorizer = TfidfVectorizer()

    X_vec = vectorizer.fit_transform(X)

    model = LogisticRegression()

    model.fit(X_vec, y)

    return model, vectorizer


def predict_role(text, model, vectorizer):

    text_vec = vectorizer.transform([text])

    prediction = model.predict(text_vec)

    return prediction[0]