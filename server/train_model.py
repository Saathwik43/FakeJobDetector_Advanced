import os
import pandas as pd
import torch
import json
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import IsolationForest
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification, Trainer, TrainingArguments
import wget

# Configuration
DATA_URL = "https://uofi.box.com/shared/static/sfw0eqvj7q49vmexpztqke7xzhspevnb.csv"
DATA_FILE = "fraudulent_jobs.csv"
MODEL_DIR = "./model"

def download_data():
    if not os.path.exists(DATA_FILE):
        print(f"Downloading data from {DATA_URL}...")
        wget.download(DATA_URL, DATA_FILE)
        print("\nDownload complete.")
    else:
        print("Data file already exists.")

def preprocess_data(df):
    # Fill missing values
    df.fillna(" ", inplace=True)
    
    # Concatenate text columns as per the original notebook's logic
    # text_cols = ['title', 'location', 'department', 'company_profile', 'description', 'requirements', 'benefits']
    df['text'] = df['title'] + " " + df['location'] + " " + df['department'] + " " + \
                 df['company_profile'] + " " + df['description'] + " " + \
                 df['requirements'] + " " + df['benefits']
    
    return df['text'].tolist(), df['fraudulent'].tolist()

def compute_metrics(pred):
    labels = pred.label_ids
    preds = pred.predictions.argmax(-1)
    precision, recall, f1, _ = precision_recall_fscore_support(labels, preds, average='binary', zero_division=0)
    acc = accuracy_score(labels, preds)
    return {
        'accuracy': acc,
        'f1': f1,
        'precision': precision,
        'recall': recall
    }

class JobDataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

def train_model():
    download_data()
    
    print("Loading data...")
    df = pd.read_csv(DATA_FILE)
    texts, labels = preprocess_data(df)
    
    # Split data (using a smaller subset for speed in this prototype if needed, but let's try full)
    train_texts, val_texts, train_labels, val_labels = train_test_split(texts, labels, test_size=0.2, random_state=42)
    
    print("Tokenizing...")
    tokenizer = DistilBertTokenizerFast.from_pretrained('distilbert-base-uncased')
    train_encodings = tokenizer(train_texts, truncation=True, padding=True, max_length=256)
    val_encodings = tokenizer(val_texts, truncation=True, padding=True, max_length=256)
    
    train_dataset = JobDataset(train_encodings, train_labels)
    val_dataset = JobDataset(val_encodings, val_labels)
    
    print("Training model...")
    training_args = TrainingArguments(
        output_dir='./results',
        num_train_epochs=3,
        per_device_train_batch_size=32,
        per_device_eval_batch_size=16,
        warmup_steps=500,
        weight_decay=0.01,
        logging_dir='./logs',
        logging_steps=10,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1"
    )

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = DistilBertForSequenceClassification.from_pretrained("distilbert-base-uncased").to(device)

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics
    )

    trainer.train()
    
    print(f"Saving model to {MODEL_DIR}...")
    model.save_pretrained(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)

    # Save DistilBERT evaluation results
    eval_results = trainer.evaluate()
    with open('results/metrics.json', 'w') as f:
        json.dump(eval_results, f, indent=4)

    print("Training Baselines...")
    vectorizer = TfidfVectorizer(max_features=10000)
    X_train = vectorizer.fit_transform(train_texts)
    X_val = vectorizer.transform(val_texts)
    
    baseline_models = {
        "LogisticRegression": LogisticRegression(max_iter=1000),
        "MultinomialNB": MultinomialNB(),
        "LinearSVC": LinearSVC()
    }
    
    baseline_metrics = {}
    for name, clf in baseline_models.items():
        clf.fit(X_train, train_labels)
        preds = clf.predict(X_val)
        precision, recall, f1, _ = precision_recall_fscore_support(val_labels, preds, average='binary', zero_division=0)
        acc = accuracy_score(val_labels, preds)
        baseline_metrics[name] = {
            'accuracy': acc, 'f1': f1, 'precision': precision, 'recall': recall
        }
        print(f"{name} - F1: {f1:.4f}, Accuracy: {acc:.4f}")
        
    with open('results/baseline_metrics.json', 'w') as f:
        json.dump(baseline_metrics, f, indent=4)
        
    print("Training Isolation Forest Anomaly Detector...")
    isolation_forest = IsolationForest(contamination=0.05, random_state=42, n_estimators=100)
    isolation_forest.fit(X_train)
    
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
    joblib.dump(isolation_forest, os.path.join(MODEL_DIR, 'isolation_forest.pkl'))
    joblib.dump(vectorizer, os.path.join(MODEL_DIR, 'tfidf_vectorizer.pkl'))

    print("Done!")

if __name__ == "__main__":
    train_model()
