import torch
from torch.utils.data import Dataset

class BERTDataset(Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        item = {
            key: torch.tensor(val[idx]) 
            for key, val in self.encodings.items()
        }
        item['label'] = torch.tensor(self.labels[idx])
        return item


def tokenize(text):        
    return tokenizer(
    text,
    padding=True,
    truncation=True,
    max_length=256   
    )


if __name__ == "__main__":
    import pandas as pd
    from sklearn.utils import shuffle
    from transformers import BertTokenizer
    from transformers import BertForSequenceClassification
    import torch
    from torch.optim import AdamW 
    from torch.nn import CrossEntropyLoss
    from torch.utils.data import DataLoader
    from tqdm import tqdm
    import pickle
    import os

    df = pd.read_csv("data/phishing_email.csv")
    df = shuffle(df, random_state=42).reset_index(drop=True)

    total = len(df)
    train_size = int(total*0.75)
    valid_size = int(total*0.15)
    test_size = total - train_size - valid_size

    train_df = df[:train_size]
    valid_df = df[train_size: train_size + valid_size]
    test_df = df[train_size + valid_size:]

    tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")

    train_text = train_df["text_combined"].tolist()
    valid_text = valid_df["text_combined"].tolist()
    test_text = test_df["text_combined"].tolist()

    train_label = train_df["label"].tolist()
    valid_label = valid_df["label"].tolist()
    test_label = test_df["label"].tolist()

    os.makedirs("tokenized_cache", exist_ok=True)

    if (
        os.path.exists("tokenized_cache/train_tokenized.pkl") and
        os.path.exists("tokenized_cache/valid_tokenized.pkl") and
        os.path.exists("tokenized_cache/test_tokenized.pkl")
    ):
        print("✅ Loading tokenized data from disk...")
        with open("tokenized_cache/train_tokenized.pkl", "rb") as f:
            train_token = pickle.load(f)
        with open("tokenized_cache/valid_tokenized.pkl", "rb") as f:
            valid_token = pickle.load(f)
        with open("tokenized_cache/test_tokenized.pkl", "rb") as f:
            test_token = pickle.load(f)
    else:
        print("🚀 Tokenizing data for the first time...")
        train_token = tokenize(train_text)
        valid_token = tokenize(valid_text)
        test_token = tokenize(test_text)

        with open("tokenized_cache/train_tokenized.pkl", "wb") as f:
            pickle.dump(train_token, f)
        with open("tokenized_cache/valid_tokenized.pkl", "wb") as f:
            pickle.dump(valid_token, f)
        with open("tokenized_cache/test_tokenized.pkl", "wb") as f:
            pickle.dump(test_token, f)

    train_dataset = BERTDataset(train_token, train_label)
    valid_dataset = BERTDataset(valid_token, valid_label)
    test_dataset  = BERTDataset(test_token,  test_label)

    train_loader = DataLoader(train_dataset, batch_size=24, shuffle=True, num_workers=1, pin_memory=True)
    valid_loader = DataLoader(valid_dataset, batch_size=24, num_workers=1, pin_memory=True)
    test_loader  = DataLoader(test_dataset,  batch_size=24, shuffle=False, num_workers=1, pin_memory=True)

    model = BertForSequenceClassification.from_pretrained("bert-base-uncased", num_labels=2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    optimizer = AdamW(model.parameters(), lr=2e-5, eps=1e-8)
    loss_fn = CrossEntropyLoss()
    epochs = 3

    for epoch in range(epochs):
        print(f"\n🔁 Epoch {epoch + 1}/{epochs}")
        model.train()
        total_train_loss = 0

        for batch in tqdm(train_loader):
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            labels = batch['label'].to(device)

            optimizer.zero_grad()

            outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            loss = outputs.loss
            total_train_loss += loss.item()

            loss.backward()
            optimizer.step()

        avg_train_loss = total_train_loss / len(train_loader)
        print(f"✅ Average training loss: {avg_train_loss:.4f}")

    save_path = "bert_phishing_detector_weights.pth"
    torch.save(model.state_dict(), save_path)
    print(f"💾 Model weights saved to {save_path}")

    print("\n🔍 Evaluating on test set...")
    model.load_state_dict(torch.load("bert_phishing_detector_weights.pth"))
    model.eval()

    correct = 0
    total = 0

    with torch.no_grad():
        for batch in tqdm(test_loader):
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            labels = batch['label'].to(device)

            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            logits = outputs.logits
            predictions = torch.argmax(logits, dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

    accuracy = correct / total
    print(f"✅ Test Accuracy: {accuracy:.4f}")
