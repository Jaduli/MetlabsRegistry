import os
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer

def download_models():
    """
    Downloads and saves the required models from Hugging Face to the local 'models' directory.
    """
    models_dir = "models"
    os.makedirs(models_dir, exist_ok=True)

    # Helsinki-NLP/opus-mt-fi-en for translation
    tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-fi-en")
    model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-fi-en")
    model.save_pretrained(os.path.join(models_dir, "opus-mt-fi-en"))
    tokenizer.save_pretrained(os.path.join(models_dir, "opus-mt-fi-en"))

    # TurkuNLP/sbert-uncased-finnish-paraphrase for Finnish embeddings
    model_fi = SentenceTransformer("TurkuNLP/sbert-uncased-finnish-paraphrase")
    model_fi.save(os.path.join(models_dir, "sbert-uncased-finnish-paraphrase"))

    # all-MiniLM-L6-v2 for English embeddings
    model_en = SentenceTransformer("all-MiniLM-L6-v2")
    model_en.save(os.path.join(models_dir, "all-MiniLM-L6-v2"))

if __name__ == "__main__":
    download_models()
