import os
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer

def download_models():
    """
    Downloads and saves the required models from Hugging Face to the local 'models' directory.
    Prioritizes a fine-tuned Opus MT model if specified via environment variable.
    """
    models_dir = "models"
    os.makedirs(models_dir, exist_ok=True)

    # --- Opus MT Model for translation (Fine-tuned or original) ---
    fine_tuned_opus_mt_id = os.getenv("FINE_TUNED_OPUS_MT_ID")
    opus_mt_model_name = fine_tuned_opus_mt_id if fine_tuned_opus_mt_id else "Helsinki-NLP/opus-mt-fi-en"
    model_path_fi_en = os.path.join(models_dir, opus_mt_model_name.replace("/", "_")) # Sanitize name for path

    if not os.path.exists(model_path_fi_en):
        print(f"Downloading {opus_mt_model_name} to {model_path_fi_en}...")
        try:
            tokenizer = MarianTokenizer.from_pretrained(opus_mt_model_name)
            model = MarianMTModel.from_pretrained(opus_mt_model_name)
            model.save_pretrained(model_path_fi_en)
            tokenizer.save_pretrained(model_path_fi_en)
            print(f"Successfully downloaded {opus_mt_model_name}.")
        except Exception as e:
            print(f"Error downloading {opus_mt_model_name}: {e}")
            if fine_tuned_opus_mt_id:
                print(f"Falling back to original model: Helsinki-NLP/opus-mt-fi-en")
                opus_mt_model_name = "Helsinki-NLP/opus-mt-fi-en"
                model_path_fi_en = os.path.join(models_dir, opus_mt_model_name.replace("/", "_"))
                if not os.path.exists(model_path_fi_en):
                    tokenizer = MarianTokenizer.from_pretrained(opus_mt_model_name)
                    model = MarianMTModel.from_pretrained(opus_mt_model_name)
                    model.save_pretrained(model_path_fi_en)
                    tokenizer.save_pretrained(model_path_fi_en)
                    print(f"Successfully downloaded fallback model: {opus_mt_model_name}.")
                else:
                    print(f"Fallback model {opus_mt_model_name} already exists at {model_path_fi_en}")
            else:
                print(f"Original model {opus_mt_model_name} could not be downloaded.")
    else:
        print(f"Model {opus_mt_model_name} already exists at {model_path_fi_en}")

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
