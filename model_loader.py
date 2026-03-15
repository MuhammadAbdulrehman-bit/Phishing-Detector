# model_loader.py
import torch
from transformers import BertForSequenceClassification, BertTokenizer

# This handles the CPU/CUDA issue once and for all
device = torch.device("cpu")
model_path = "bert_phishing_detector_weights.pth"

def load_resources():
    print("Loading BERT model and tokenizer...")
    model = BertForSequenceClassification.from_pretrained("bert-base-uncased", num_labels=2)
    # The fix for your error: map_location=device
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.to(device)
    model.eval()
    tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")
    return model, tokenizer

# Initialize them here so other files can just import the 'live' objects
model, tokenizer = load_resources()