from fastapi import FastAPI
from pydantic import BaseModel
from transformers import MarianMTModel, MarianTokenizer
from sentence_transformers import SentenceTransformer

app = FastAPI()

# Load models
translation_model_name = 'Helsinki-NLP/opus-mt-fi-en'
translation_tokenizer = MarianTokenizer.from_pretrained(translation_model_name)
translation_model = MarianMTModel.from_pretrained(translation_model_name)

embedding_model_fi_name = 'TurkuNLP/sbert-uncased-finnish-paraphrase'
embedding_model_fi = SentenceTransformer(embedding_model_fi_name)

embedding_model_en_name = 'all-MiniLM-L6-v2'
embedding_model_en = SentenceTransformer(embedding_model_en_name)

class InputText(BaseModel):
    text: str

@app.post("/process")
async def process_text(input_text: InputText):
    # Translate
    translated = translation_model.generate(**translation_tokenizer(input_text.text, return_tensors="pt", padding=True))
    translated_text_raw = [translation_tokenizer.decode(t, skip_special_tokens=True) for t in translated][0]

    # If translated text is significantly longer than original, it might be a bad translation.
    # Using a simple ratio, e.g., if translated text is more than 3 times longer than original.
    # Also, ensure it's not excessively long
    if len(translated_text_raw) > 3 * len(input_text.text) or len(translated_text_raw) > 100:
        translated_text = "Translation Failed"
        embedding_en = None # No meaningful embedding for a failed translation
    else:
        translated_text = translated_text_raw
        embedding_en = embedding_model_en.encode(translated_text).tolist()

    # Generate Finnish embedding
    embedding_fi = embedding_model_fi.encode(input_text.text).tolist()

    return {
        "translated_text": translated_text,
        "embedding_fi": embedding_fi,
        "embedding_en": embedding_en
    }
