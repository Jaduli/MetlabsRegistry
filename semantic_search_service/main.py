from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer
#import deepl

app = FastAPI()

# ==========================================================
#  Translation setup
# ==========================================================

# ---- Option 1: DeepL SDK ----
""" DEEPL_API_KEY = "edf6b7d5-6bfb-402d-9108-ae660096a672:fx"  # TODO: move to env file
deepl_client = deepl.DeepLClient(DEEPL_API_KEY)

def translate_fi_to_en(text: str) -> str:
    
    # Translates Finnish text to English using DeepL Free API via official SDK.
    # Returns 'Translation Failed' if an error or invalid translation occurs.

    if not DEEPL_API_KEY:
        return "Translation Failed (no API key)"

    try:
        # TODO: batch translation
        result = deepl_client.translate_text(text, target_lang="EN-US")
        translated_text = result.text.strip()
        print("text: " + translated_text)

        # Simple sanity check
        if len(translated_text) > 3 * len(text) or len(translated_text) > 100:
            return "Translation Failed"
        return translated_text

    except Exception:
        return "Translation Failed" """

# ---- Option 2: Helsinki-NLP model ----

translation_model_path = "/app/models/opus-mt-fi-en"
translation_tokenizer = MarianTokenizer.from_pretrained(translation_model_path, local_files_only=True)
translation_model = MarianMTModel.from_pretrained(translation_model_path, local_files_only=True)

# TODO: Retry translation if fails
def translate_fi_to_en(text: str) -> str:
    try:
        tokens = translation_tokenizer(text, return_tensors="pt", padding=True)
        translated = translation_model.generate(**tokens)
        result = translation_tokenizer.decode(translated[0], skip_special_tokens=True).strip()
        if len(result) > 3 * len(text) or len(result) > 100:
            return "Translation Failed"
        return result
    except Exception:
        return "Translation Failed"


# ==========================================================
#  Embedding setup
# ==========================================================

embedding_model_fi_path = "/app/models/sbert-uncased-finnish-paraphrase"
embedding_model_en_path = "/app/models/all-MiniLM-L6-v2"

# Multilingual option: sentence-transformers/paraphrase-multilingual-mpnet-base-v2

embedding_model_fi = SentenceTransformer(embedding_model_fi_path, local_files_only=True)
embedding_model_en = SentenceTransformer(embedding_model_en_path, local_files_only=True)

# ==========================================================
#  FastAPI schema
# ==========================================================

class InputText(BaseModel):
    text: str

# ==========================================================
#  Enndpoints
# ==========================================================

context_prefix_fi = "laboratorioinstrumentti: "
context_prefix_en = "laboratory instrument: "

#context_prefix = "lab equipment "
#context_prefix = "scientific equipment "

@app.post("/process")
async def process_text(input_text: InputText):
    fi_text = context_prefix_fi + input_text.text.strip()

    # Translate using the active translation function
    translated_text = translate_fi_to_en(fi_text)

    # Generate embeddings
    embedding_fi = embedding_model_fi.encode(fi_text).tolist()
    embedding_en = (
        embedding_model_en.encode(translated_text).tolist()
        if translated_text != "Translation Failed"
        else None
    )

    # What if input_text contains ': ' ??
    translated_text = translated_text.split(': ')[-1]

    return {
        "translated_text": translated_text,
        "embedding_fi": embedding_fi,
        "embedding_en": embedding_en,
    }

@app.post("/embed_fi")
async def embed_fi(input_text: InputText):
    embedding = embedding_model_fi.encode(context_prefix_fi + input_text.text.strip()).tolist()
    return {"embedding": embedding}

@app.post("/embed_en")
async def embed_en(input_text: InputText):
    embedding = embedding_model_en.encode(context_prefix_en + input_text.text.strip()).tolist()
    return {"embedding": embedding}
