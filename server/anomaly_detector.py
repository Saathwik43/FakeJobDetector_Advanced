import os
import joblib

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model")

def load_anomaly_detector() -> tuple:
    """Loads and returns (IsolationForest, TfidfVectorizer) from disk."""
    iso_path = os.path.join(MODEL_DIR, "isolation_forest.pkl")
    vec_path = os.path.join(MODEL_DIR, "tfidf_vectorizer.pkl")
    
    if os.path.exists(iso_path) and os.path.exists(vec_path):
        model = joblib.load(iso_path)
        vectorizer = joblib.load(vec_path)
        return model, vectorizer
    return None, None

def predict_anomaly(text: str, model, vectorizer) -> bool:
    """Returns True if the text is statistically anomalous (likely fraud)."""
    if not model or not vectorizer:
        return False
        
    vector = vectorizer.transform([text])
    prediction = model.predict(vector)[0]
    return prediction == -1
