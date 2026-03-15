import re
import torch
from transformers import BertTokenizer, BertForSequenceClassification
import torch.nn.functional as F
from email_processor import clean_email_text  
from model_loader import model, tokenizer, device

SUSPICIOUS_KEYWORDS = [
    "verify your account", "login now", "secure your account",
    "unusual activity", "suspended", "confirm password",
    "unauthorized", "reset your password", "click below",
    "account locked", "urgent action", "security alert", "immediately", 
    "reset password", "update your account", "account verification", "change your password",
    "unauthorized access", "account compromised", "suspicious activity",
]

SAFE_KEYWORDS = [
    "unsubscribe", "course", "certification", "sale", "discount", "reward",
    "promotion", "training", "webinar", "free game", "newsletter", "event", "50%",
    "70%", "25%", 
]

def contains_suspicious_links(text):
    return bool(re.search(r'https?://[^ ]*(\d{1,3}\.){3}\d{1,3}', text)) or \
           bool(re.search(r'https?://[^ ]*(account|security|verify|login|update)[^ ]*\.(com|net|org)', text))

def contains_phishing_keywords(text):
    lowered = text.lower()
    return any(keyword in lowered for keyword in SUSPICIOUS_KEYWORDS)

def contains_safe_keywords(text):
    lowered = text.lower()
    return any(keyword in lowered for keyword in SAFE_KEYWORDS)

def predict_email(email_text):
    raw_text = email_text  
    cleaned_text = clean_email_text(email_text)
    cleaned_text = cleaned_text[:1500]  

    encoding = tokenizer(
        cleaned_text,
        truncation=True,
        padding=True,
        max_length=256,
        return_tensors="pt"
    )

    input_ids = encoding["input_ids"].to(device)
    attention_mask = encoding["attention_mask"].to(device)

    with torch.no_grad():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        logits = outputs.logits
        probs = F.softmax(logits, dim=1)
        prediction = torch.argmax(probs, dim=1).item()
        confidence = probs[0][prediction].item()

    label_map = {0: "Legit", 1: "Phishing"}
    label = label_map[prediction]


    heuristic_flag = (
        contains_suspicious_links(raw_text) or
        contains_phishing_keywords(raw_text)
    )


    if label == "Legit" and heuristic_flag and confidence < 0.85:
        label = "Phishing (heuristic override)"
    elif label == "Phishing" and not heuristic_flag and confidence < 0.65:
        label = "Uncertain – Needs Review"
    elif label == "Phishing" and not heuristic_flag and confidence > 0.85 and contains_safe_keywords(cleaned_text):
        label = "Legit (heuristic override)"

    return f"{label} (Confidence: {round(confidence * 100, 2)}%)"


if __name__ == "__main__":
    email_text = """
Our biggest sale of the year is back
Inbox

Epic Games <store@email.epicgames.com> Unsubscribe
Thu, May 15, 11:48 PM (6 days ago)
to me

Epic Games Store Logo

THE EPIC MEGA SALE IS BACK!
Savings up to 75%, weekly free games, exciting featured giveaways, and 20% Epic Rewards now through June 12, 2025, 11am ET

SHOP NOW

EPIC REWARDS BOOSTED TO 20%
Epic Rewards are boosted to 20% during the MEGA Sale. Save on your next purchase now! Learn more about Epic Rewards here.

CHECK IT OUT

FEATURED GIVEAWAYS
Cosmetic Giveaway drops from the biggest games are live now—grab yours and stand out.

CLAIM NOW

A CURE FOR DECISION FATIGUE
Learn more about all the MEGA Sale has to offer in our Buyer’s Guide featuring discount highlights, free games information, and details on this year’s free in-game offers.

READ MORE
Need Help?
© 2025 Epic Games, Inc. All rights reserved. Epic, Epic Games, the Epic Games logo, Unreal, Unreal Engine, the Unreal Engine logo, Epic Games Store, and the Epic Games Store logo are trademarks or registered trademarks of Epic Games, Inc. in the USA and elsewhere. All other trademarks are the property of their respective owners.

Terms of Service | Privacy Policy | Website |

Unsubscribe   | Manage Your Preferences
Box 254, 2474 Walnut Street, Cary, North Carolina, 27518
"""
    result = predict_email(email_text)
    print(f"Prediction: {result}")
