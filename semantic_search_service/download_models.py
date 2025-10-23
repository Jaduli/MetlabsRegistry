import os
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer

def download_models():
    """
    Downloads and saves the required models from Hugging Face to the local 'models' directory.
    """
    models_dir = "models"
    os.makedirs(models_dir, exist_ok=True)

    # Model: Helsinki-NLP/opus-mt-fi-en for translation
    model_path_fi_en = os.path.join(models_dir, "opus-mt-fi-en")
    if not os.path.exists(model_path_fi_en):
        print(f"Downloading Helsinki-NLP/opus-mt-fi-en to {model_path_fi_en}...")
        tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-fi-en")
        model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-fi-en")
        model.save_pretrained(model_path_fi_en)
        tokenizer.save_pretrained(model_path_fi_en)
    else:
        print(f"Model Helsinki-NLP/opus-mt-fi-en already exists at {model_path_fi_en}")

    # Model: TurkuNLP/sbert-uncased-finnish-paraphrase for Finnish embeddings
    model_path_fi_sbert = os.path.join(models_dir, "sbert-uncased-finnish-paraphrase")
    if not os.path.exists(model_path_fi_sbert):
        print(f"Downloading TurkuNLP/sbert-uncased-finnish-paraphrase to {model_path_fi_sbert}...")
        model_fi = SentenceTransformer("TurkuNLP/sbert-uncased-finnish-paraphrase")
        model_fi.save(model_path_fi_sbert)
    else:
        print(f"Model TurkuNLP/sbert-uncased-finnish-paraphrase already exists at {model_path_fi_sbert}")

    # Model: all-MiniLM-L6-v2 for English embeddings
    model_path_en_minilm = os.path.join(models_dir, "all-MiniLM-L6-v2")
    if not os.path.exists(model_path_en_minilm):
        print(f"Downloading all-MiniLM-L6-v2 to {model_path_en_minilm}...")
        model_en = SentenceTransformer("all-MiniLM-L6-v2")
        model_en.save(model_path_en_minilm)
    else:
        print(f"Model all-MiniLM-L6-v2 already exists at {model_path_en_minilm}")

if __name__ == "__main__":
    download_models()
