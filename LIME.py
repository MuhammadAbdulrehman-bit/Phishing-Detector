from lime.lime_text import LimeTextExplainer
import numpy as np
import torch
from transformers import BertForSequenceClassification, BertTokenizer
from email_processor import clean_email_text
from model_loader import model, tokenizer

def bert_predict_proba(texts):
    if isinstance(texts, str):
        texts = [texts]
    inputs = tokenizer(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probs = torch.softmax(logits, dim=1)
    return probs.cpu().numpy()

def explain_email_with_lime(email_text, num_features=5):
    explainer = LimeTextExplainer(class_names=["Legit", "Phishing"])
    explanation = explainer.explain_instance(
        email_text,
        bert_predict_proba,
        num_features=num_features,
        labels=[1],  # Assuming label 1 = Phishing
        num_samples=500
    )
    return explanation.as_list(label=1)
