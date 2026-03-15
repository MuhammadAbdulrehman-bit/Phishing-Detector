import re
import nltk
from bs4 import BeautifulSoup

def clean_email_text(text):
    text = text.lower()

    text = re.sub(r'http\S+|www\S+|https\S+', '', text)
    
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()
