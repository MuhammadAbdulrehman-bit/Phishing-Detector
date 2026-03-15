#  AI-Powered Phishing Detector (BERT + LIME)

An advanced phishing detection system developed during my **AI Backend Engineering Internship** at **PM Accelerator**. This project utilizes deep learning for classification and Explainable AI (XAI) to interpret model decisions.

## Overview
This application identifies malicious emails by analyzing text content. Unlike "black-box" models, this system provides a **LIME (Local Interpretable Model-Agnostic Explanations)** dashboard to show exactly which words influenced the prediction.

### Key Features
* **Deep Learning Classifier**: Powered by `bert-base-uncased` fine-tuned for phishing detection.
* **Explainable AI**: Integrated LIME to highlight "Phishing" vs "Legit" word contributions.
* **Heuristic Layer**: Combines NLP with regex-based link checking and keyword analysis.
* **Gmail Integration**: Uses the Google Gmail API for real-time inbox monitoring.
* **Background Protection**: Features a system tray icon with desktop notifications.

## 🛠️ Tech Stack
* **Language**: Python 3.10
* **AI/ML**: PyTorch, Transformers (Hugging Face), Scikit-learn
* **XAI**: LIME
* **GUI**: PyQt6
* **Data Handling**: Pandas, NumPy

##  Installation & Setup

1. **Clone the Repository**
   ```bash
   git clone [https://github.com/MuhammadAbdulrehman-bit/Phishing-Detector.git](https://github.com/MuhammadAbdulrehman-bit/Phishing-Detector.git)
   cd Phishing-Detector

2. **Create a Virtual Environment**
   ```bash
   python -m venv phishing_env
   phishing_env\Scripts\activate  # On Windows
   source phishing_env/bin/activate  # On macOS/Linux

3. **Install Dependencies**
   ```bash
   pip install -r requirement.txt

4. **Add Required Files**
Due to size limits and security, the following files are ignored by Git. You must add them to the root directory manually:
* bert_phishing_detector_weights.pth: The trained model weights.
* credentials.json: Your Google Cloud Console API credentials.

##  Usage
To launch the desktop application:
```bash
python main.py
```
##  How it Works

1. **Preprocessing**: Emails are cleaned using `email_processor.py` and truncated to 256 tokens.
2. **Inference**: The BERT model, managed by `model_loader.py`, generates a probability score for "Phishing" vs "Legit".
3. **Heuristic Check**: If the model is uncertain, a rule-based system in `predict_email.py` checks for suspicious links or urgent keywords.
4. **Explanation**: The `LIME.py` module generates a weight map showing word-level impact on the final decision.

---
*Developed as part of the universtiy course projects.*
