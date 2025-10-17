from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer
from typing import List
import torch
import os, gc
import logging
import sys

app = FastAPI()

# ==========================================================
# Logging setup
# ==========================================================
# Configure logging
log_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Add a handler to output to stdout
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(log_formatter)
logger.addHandler(handler)

# ========================================================== 
# Memory optimization settings
# ==========================================================
# Disable gradient computation globally for inference
torch.set_grad_enabled(False)

#torch.set_num_threads(2)  # Adjust based on available cores
""" # Limit thread usage to prevent memory bloat
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2" """

# ==========================================================
#  Translation setup
# ==========================================================

translation_model_path = "/app/models/opus-mt-fi-en"
translation_tokenizer = MarianTokenizer.from_pretrained(
    translation_model_path, 
    local_files_only=True
)
translation_model = MarianMTModel.from_pretrained(
    translation_model_path, 
    local_files_only=True
)

# Put models in evaluation mode (disables dropout, batchnorm updates)
translation_model.eval()

# TODO: Retry translation if fails
def translate_fi_to_en(text: str) -> str:
    try:
        tokens = translation_tokenizer(text, return_tensors="pt", padding=True)
        translated = translation_model.generate(**tokens)
        result = translation_tokenizer.decode(translated[0], skip_special_tokens=True).strip()
        if len(result) > 3 * len(text) or len(result) > 100:
            return "Translation Failed"
        # If prefix is applied
        result = result.split(': ')[-1]
        return result
    except Exception as e:
        logger.error(f"Translation failed for text: '{text}'. Error: {e}", exc_info=True)
        return "Translation Failed"
    
def translate_fi_to_en_batch(texts: List[str]) -> List[str]:
    """Batch translate Finnish texts to English efficiently"""
    try:
        # Tokenize all input texts at once
        tokens = translation_tokenizer(
            texts,
            return_tensors="pt",
            padding=True,
            truncation=True
        )

        # Generate all translations
        translated = translation_model.generate(**tokens)

        # Batch decode all generated sequences
        decoded_texts = translation_tokenizer.batch_decode(
            translated,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True
        )

        # Clean up tensors immediately
        del tokens, translated

        # Optional cleanup and validation
        results = []
        for original, result in zip(texts, decoded_texts):
            result = result.strip()
            if len(result) > 3 * len(original) or len(result) > 100:
                result = "Translation Failed"
            else:
                # If prefix is applied
                result = result.split(': ')[-1]
            results.append(result)

        return results

    except Exception as e:
        logger.error(f"Batch translation failed for {len(texts)} texts. Error: {e}", exc_info=True)
        # Return failure for all if translation fails
        return ["Translation Failed"] * len(texts)

# ==========================================================
#  Embedding setup
# ==========================================================

embedding_model_fi_path = "/app/models/sbert-uncased-finnish-paraphrase"
embedding_model_en_path = "/app/models/all-MiniLM-L6-v2"

# Multilingual option: sentence-transformers/paraphrase-multilingual-mpnet-base-v2

embedding_model_fi = SentenceTransformer(
    embedding_model_fi_path, 
    local_files_only=True,
    device='cpu'
)
embedding_model_en = SentenceTransformer(
    embedding_model_en_path, 
    local_files_only=True,
    device='cpu'
)

# Set models to eval mode
embedding_model_fi.eval()
embedding_model_en.eval()

# ========================================================== 
# Memory cleanup utility
# ==========================================================
def cleanup_memory():
    """Force memory cleanup garbage collection"""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    # Force Python garbage collection
    gc.collect(2)  # Full collection

# ==========================================================
#  FastAPI schema
# ==========================================================

class InputText(BaseModel):
    text: str

class InputTexts(BaseModel):
    texts: List[str]

# ==========================================================
#  Enndpoints
# ==========================================================

context_prefix_fi = "tieteellinen instrumentti tai laite: "
context_prefix_en = "scientific instrument or apparatus: "

#context_prefix = "lab equipment "
#context_prefix = "scientific equipment "

# ==========================================================
#  Main endpoint
# ==========================================================

@app.post("/process")
async def process_text(input_text: InputText):
    fi_text = input_text.text.strip()

    # Translate text
    translated_text = translate_fi_to_en(context_prefix_fi + fi_text)

    # Generate embeddings
    embedding_fi = embedding_model_fi.encode(fi_text).tolist()
    embedding_en = (
        embedding_model_en.encode(translated_text).tolist()
        if translated_text != "Translation Failed"
        else None
    )

    return {
        "translated_text": translated_text,
        "embedding_fi": embedding_fi,
        "embedding_en": embedding_en,
    }

MAX_BATCH_SIZE = 256

@app.post("/process_batch")
async def process_batch_text(input_texts: InputTexts):
    """Batch process multiple texts for translations and embeddings"""
    if len(input_texts.texts) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Payload too large. Maximum batch size is {MAX_BATCH_SIZE}."
        )
    prefix_texts = [context_prefix_fi + text.strip() for text in input_texts.texts]

    # Batch translate all Finnish texts to English
    translated_texts = translate_fi_to_en_batch(prefix_texts)

    BATCH_SIZE = 100
    # Generate Finnish embeddings
    embeddings_fi = embedding_model_fi.encode(
        input_texts.texts, 
        batch_size=BATCH_SIZE, 
        show_progress_bar=False,
        convert_to_numpy=True
    )
    
    # Generate English embeddings only for successful translations
    valid_translations = [t for t in translated_texts if t != "Translation Failed"]
    if valid_translations:
        embeddings_en_valid = embedding_model_en.encode(
            valid_translations,
            batch_size=BATCH_SIZE, 
            show_progress_bar=False,
            convert_to_numpy=True
        )
        # Build dictionary for quick lookup
        en_embeddings_dict = {
            text: emb.tolist() for text, emb in zip(valid_translations, embeddings_en_valid)
        }
    else:
        en_embeddings_dict = {}

    # Combine results
    results = []
    for i, (fi_text, translated_text) in enumerate(zip(input_texts.texts, translated_texts)):
        results.append({
            "translated_text": translated_text,
            "embedding_fi": embeddings_fi[i].tolist(),
            "embedding_en": en_embeddings_dict.get(translated_text)
            if translated_text != "Translation Failed" else None,
        })

    # Delete all intermediate variables
    del embeddings_fi, en_embeddings_dict, translated_texts, prefix_texts
    cleanup_memory()

    return results

@app.post("/embed_fi")
async def embed_fi(input_text: InputText):
    embedding = embedding_model_fi.encode(input_text.text.strip()).tolist()
    return {"embedding": embedding}

@app.post("/embed_en")
async def embed_en(input_text: InputText):
    embedding = embedding_model_en.encode(input_text.text.strip()).tolist()
    return {"embedding": embedding}
