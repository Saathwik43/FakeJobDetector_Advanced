import os
import json
import torch
from flask import Flask, request, jsonify
from flask_cors import CORS
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification

from linguistic_features import extract_features, get_flag_labels
from anomaly_detector import load_anomaly_detector, predict_anomaly
from explainability import explain_prediction

app = Flask(__name__)
CORS(app)


# Get the absolute path of the directory containing this script (server/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Model directory is in the parent directory of server/
MODEL_DIR = os.path.join(os.path.dirname(BASE_DIR), "model")

model = None
tokenizer = None
device = None
anomaly_model = None
tfidf_vectorizer = None

def load_model():
    global model, tokenizer, device, anomaly_model, tfidf_vectorizer
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    if os.path.exists(MODEL_DIR):
        print("Loading model...")
        model = DistilBertForSequenceClassification.from_pretrained(MODEL_DIR).to(device)
        tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_DIR)
        model.eval()
        print("Model loaded.")
    else:
        print("Model not found! Please run train_model.py first.")
        
    print("Loading anomaly detector...")
    anomaly_model, tfidf_vectorizer = load_anomaly_detector()
    if anomaly_model:
        print("Anomaly detector loaded.")
    else:
        print("Anomaly detector not found.")

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "status": "active",
        "service": "Fake Job Detector API",
        "model_loaded": model is not None,
        "anomaly_detector_loaded": anomaly_model is not None
    })

@app.route('/metrics', methods=['GET'])
def get_metrics():
    metrics_path = os.path.join(os.path.dirname(BASE_DIR), "results", "metrics.json")
    if os.path.exists(metrics_path):
        with open(metrics_path, 'r') as f:
            return jsonify(json.load(f))
    return jsonify({"error": "Metrics not found"}), 404

@app.route('/analyze', methods=['POST'])
def analyze():
    if not model:
        return jsonify({"error": "Model not loaded"}), 500
    
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
    inputs = {k: v.to(device) for k, v in inputs.items()}
    
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probabilities = torch.softmax(logits, dim=1).tolist()[0]
    
    fraud_prob = probabilities[1]
    
    # 1. Linguistic Features
    features = extract_features(text)
    linguistic_flags = get_flag_labels(features)
    
    # 2. Anomaly Detection
    anomaly_flag = predict_anomaly(text, anomaly_model, tfidf_vectorizer)
    
    # 3. Hybrid Trust Score
    base_score = (1 - fraud_prob) * 100
    penalty = 10 if anomaly_flag else 0
    trust_score = max(0, min(100, base_score - penalty))
    
    is_fraud = fraud_prob > 0.5
    
    # 4. Explainability (only if considered fraud or high probability)
    explanations = []
    if is_fraud:
        explanations = explain_prediction(text, model, tokenizer, device)
        
    return jsonify({
        "trust_score": round(trust_score, 2),
        "is_fraud": is_fraud,
        "fraud_probability": round(fraud_prob, 3),
        "anomaly_flag": anomaly_flag,
        "linguistic_flags": linguistic_flags,
        "fraud_signal_count": features["fraud_signal_count"],
        "explanations": explanations
    })

if __name__ == '__main__':
    load_model()
    app.run(debug=True, port=5000)
