import os
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

os.makedirs("models", exist_ok=True)

def load_text_dataset(path):
    # Supports CSV columns v1/v2, label/text, or original UCI TSV.
    try:
        df = pd.read_csv(path, encoding="latin-1")
        if {"v1", "v2"}.issubset(df.columns):
            df = df[["v1", "v2"]].rename(columns={"v1": "label", "v2": "text"})
        elif not {"label", "text"}.issubset(df.columns):
            df = pd.read_csv(path, sep="\t", header=None,
                             names=["label", "text"], encoding="latin-1")
    except Exception:
        df = pd.read_csv(path, sep="\t", header=None,
                         names=["label", "text"], encoding="latin-1")
    return df[["label", "text"]].dropna()

datasets = []
for path in ["data/sms_spam.csv", "data/email_spam.csv"]:
    if os.path.exists(path):
        datasets.append(load_text_dataset(path))

if not datasets:
    raise SystemExit("Add data/sms_spam.csv. See README.md for instructions.")

df = pd.concat(datasets, ignore_index=True)
df["label"] = df["label"].astype(str).str.strip().str.lower()
df["text"] = df["text"].astype(str).str.strip()
df["label"] = df["label"].replace({
    "not spam": "ham", "legitimate": "ham", "0": "ham", "1": "spam"
})
df = df[df["label"].isin(["ham", "spam"]) & (df["text"] != "")]

if df["label"].nunique() != 2:
    raise SystemExit("Training data must contain both ham and spam labels.")

X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42,
    stratify=df["label"]
)

text_model = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True, stop_words="english",
        ngram_range=(1, 2), max_features=50000
    )),
    ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced"))
])
text_model.fit(X_train, y_train)
pred = text_model.predict(X_test)

print("Text model accuracy:", round(accuracy_score(y_test, pred) * 100, 2), "%")
print(classification_report(y_test, pred, zero_division=0))
print("Confusion matrix:\n", confusion_matrix(y_test, pred))
joblib.dump(text_model, "models/text_model.joblib")
print("Saved models/text_model.joblib")

# Optional separately trained phishing URL model.
url_path = "data/url_dataset.csv"
if os.path.exists(url_path):
    urls = pd.read_csv(url_path).dropna(subset=["url", "label"])
    urls["url"] = urls["url"].astype(str)
    urls["label"] = urls["label"].astype(str).str.lower().str.strip()
    urls["label"] = urls["label"].replace({
        "bad": "phishing", "malicious": "phishing",
        "good": "legitimate", "benign": "legitimate"
    })
    urls = urls[urls["label"].isin(["phishing", "legitimate"])]
    if urls["label"].nunique() == 2:
        xu_train, xu_test, yu_train, yu_test = train_test_split(
            urls["url"], urls["label"], test_size=0.2,
            random_state=42, stratify=urls["label"]
        )
        url_model = Pipeline([
            ("tfidf", TfidfVectorizer(
                analyzer="char", ngram_range=(3, 5),
                lowercase=True, max_features=60000
            )),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced"))
        ])
        url_model.fit(xu_train, yu_train)
        url_pred = url_model.predict(xu_test)
        print("URL model accuracy:", round(accuracy_score(yu_test, url_pred) * 100, 2), "%")
        print(classification_report(yu_test, url_pred, zero_division=0))
        joblib.dump(url_model, "models/url_model.joblib")
        print("Saved models/url_model.joblib")
    else:
        print("URL dataset needs both phishing and legitimate labels; URL model skipped.")
else:
    print("No URL dataset: app will show URL screening unavailable.")
