import os
import pandas as pd
import torch
from torch.utils.data import Dataset
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification, Trainer, TrainingArguments
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

class PhishingDataset(Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

def compute_metrics(pred):
    labels = pred.label_ids
    preds = pred.predictions.argmax(-1)
    precision, recall, f1, _ = precision_recall_fscore_support(labels, preds, average='binary')
    acc = accuracy_score(labels, preds)
    return {
        'accuracy': acc,
        'f1': f1,
        'precision': precision,
        'recall': recall
    }

def train_distilbert_v2():
    # Detect Paths
    # Current file: PROJECT/Backend/models/phishing/phishing_email_distilbert_v2.py
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    
    input_file = os.path.join(project_root, "Data", "Phishing", "phishing_emails_cleaned.csv")
    model_dir = os.path.join(project_root, "assets", "phishing_email_distilbert_v2")
    
    print(f"[*] Starting Phishing Email V2 Training (DistilBERT Fine-tuning)")
    
    if not os.path.exists(input_file):
        print(f"[!] Error: Dataset not found.")
        return

    # 1. Load data
    print("[-] Loading dataset...")
    df = pd.read_csv(input_file)
    
    # Use a subset if dataset is too large (> 50k) for demonstration efficiency
    if len(df) > 50000:
        print(f"    Dataset too large for quick fine-tuning ({len(df)} rows). Sampling 50,000 for training.")
        df = df.sample(50000, random_state=42)

    X = df['email_text'].fillna("").astype(str).tolist()
    y = df['label'].tolist()

    # Split
    train_texts, val_texts, train_labels, val_labels = train_test_split(X, y, test_size=0.2, random_state=42)

    # 2. Tokenization
    print("[-] Tokenizing texts...")
    tokenizer = DistilBertTokenizerFast.from_pretrained('distilbert-base-uncased')
    train_encodings = tokenizer(train_texts, truncation=True, padding=True, max_length=128)
    val_encodings = tokenizer(val_texts, truncation=True, padding=True, max_length=128)

    train_dataset = PhishingDataset(train_encodings, train_labels)
    val_dataset = PhishingDataset(val_encodings, val_labels)

    # 3. Model Setup
    print("[-] Initializing DistilBERT...")
    device = torch.device('cuda') if torch.cuda.is_available() else (torch.device('mps') if torch.backends.mps.is_available() else torch.device('cpu'))
    print(f"    Using device: {device}")
    
    model = DistilBertForSequenceClassification.from_pretrained('distilbert-base-uncased', num_labels=2)
    model.to(device)

    # 4. Training Arguments
    training_args = TrainingArguments(
        output_dir='./results',
        num_train_epochs=1,
        per_device_train_batch_size=16,
        per_device_eval_batch_size=64,
        warmup_steps=100,
        weight_decay=0.01,
        logging_dir='./logs',
        logging_steps=50,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        report_to="none" # Disable external logging (wandb etc)
    )

    # 5. Training
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics
    )

    print("[-] Fine-tuning model...")
    trainer.train()

    # 6. Save Model
    print(f"[-] Saving model and tokenizer to {model_dir}")
    os.makedirs(model_dir, exist_ok=True)
    model.save_pretrained(model_dir)
    tokenizer.save_pretrained(model_dir)
    print(f"[SUCCESS] DistilBERT V2 Phishing Model Saved.")

if __name__ == "__main__":
    train_distilbert_v2()
