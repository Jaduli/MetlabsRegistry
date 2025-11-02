from typing import List
import gc
import re
import torch
from models import (
    get_translation_components,
    get_embedding_model_fi,
    get_embedding_model_en,
    CONTEXT_PREFIX_EN,
    logger,
)

# ==========================================================
# Translation Functions
# ==========================================================

_context_pattern_cache = {}


def _strip_context_prefix(text: str, expected_prefix: str) -> str:
    """Remove the injected context prefix in a case-insensitive, punctuation-tolerant way."""
    normalized = text.strip()
    if not expected_prefix:
        return normalized

    cache_key = expected_prefix.lower()
    pattern = _context_pattern_cache.get(cache_key)
    if pattern is None:
        prefix_core = expected_prefix.strip()
        # Drop trailing colon (if present) and surrounding whitespace
        if prefix_core.endswith(":"):
            prefix_core = prefix_core[:-1]
        prefix_core = prefix_core.rstrip()
        pattern = re.compile(rf"^{re.escape(prefix_core)}\s*[:：]\s*", re.IGNORECASE)
        _context_pattern_cache[cache_key] = pattern

    stripped = pattern.sub("", normalized, count=1)
    return stripped.lstrip() if stripped != normalized else normalized


def translate_fi_to_en(text: str) -> str:
    try:
        tokenizer, model = get_translation_components()
        tokens = tokenizer(text, return_tensors="pt", padding=True)
        translated = model.generate(**tokens)
        result = tokenizer.decode(translated[0], skip_special_tokens=True).strip()
        if len(result) > 3 * len(text) or len(result) > 100:
            return "Translation Failed"
        # Remove injected context prefix only when it matches the expected pattern
        return _strip_context_prefix(result, CONTEXT_PREFIX_EN)
    except Exception as e:
        logger.error(f"Translation failed for text: '{text}'. Error: {e}", exc_info=True)
        return "Translation Failed"

def translate_fi_to_en_batch(texts: List[str]) -> List[str]:
    """Batch translate Finnish texts to English efficiently"""
    try:
        tokenizer, model = get_translation_components()
        # Tokenize all input texts at once
        tokens = tokenizer(
            texts,
            return_tensors="pt",
            padding=True,
            truncation=True
        )

        # Generate all translations
        translated = model.generate(**tokens)

        # Batch decode all generated sequences
        decoded_texts = tokenizer.batch_decode(
            translated,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True
        )

        # Clean up tensors immediately
        del tokens, translated

        # Translation cleanup and validation
        results = []
        for original, result in zip(texts, decoded_texts):
            result = result.strip()
            if len(result) > 3 * len(original) or len(result) > 100:
                result = "Translation Failed"
            else:
                # Remove injected context prefix only when it matches the expected pattern
                result = _strip_context_prefix(result, CONTEXT_PREFIX_EN)
            results.append(result)

        return results

    except Exception as e:
        logger.error(f"Batch translation failed for {len(texts)} texts. Error: {e}", exc_info=True)
        # Return failure for all if translation fails
        return ["Translation Failed"] * len(texts)

# ==========================================================
# Embedding Functions
# ==========================================================
def embed_fi(text: str) -> list:
    """Generate Finnish embedding for a single text"""
    model = get_embedding_model_fi()
    return model.encode(text).tolist()

def embed_en(text: str) -> list:
    """Generate English embedding for a single text"""
    model = get_embedding_model_en()
    return model.encode(text).tolist()

def embed_fi_batch(texts: List[str], batch_size: int = 100) -> list:
    """Generate Finnish embeddings for multiple texts"""
    model = get_embedding_model_fi()
    return model.encode(
        texts, 
        batch_size=batch_size, 
        show_progress_bar=False,
        convert_to_numpy=True
    )

def embed_en_batch(texts: List[str], batch_size: int = 100) -> list:
    """Generate English embeddings for multiple texts"""
    model = get_embedding_model_en()
    return model.encode(
        texts,
        batch_size=batch_size, 
        show_progress_bar=False,
        convert_to_numpy=True
    )

# ==========================================================
# Memory Cleanup
# ==========================================================
def cleanup_memory():
    """Force memory cleanup garbage collection"""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    # Force Python garbage collection
    gc.collect(2)  # Full collection
