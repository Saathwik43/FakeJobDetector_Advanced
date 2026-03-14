from lime.lime_text import LimeTextExplainer
import torch
import torch.nn.functional as F

explainer = LimeTextExplainer(class_names=["Real", "Fake"])

def explain_prediction(text: str, model, tokenizer, device) -> list[dict]:
    """Returns top-5 words contributing to the fraud decision."""
    
    def predict_proba(texts):
        inputs = tokenizer(texts, return_tensors="pt", padding=True, truncation=True, max_length=512)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = model(**inputs)
            logits = outputs.logits
            probs = F.softmax(logits, dim=1)
        return probs.cpu().numpy()
        
    try:
        explanation = explainer.explain_instance(text, predict_proba, num_features=5, num_samples=300)
        
        explanations = []
        for word, score in explanation.as_list():
            if score > 0:
                explanations.append({
                    "word": word,
                    "contribution": round(score, 3)
                })
        return explanations
    except Exception as e:
        print(f"LIME error: {e}")
        return []
