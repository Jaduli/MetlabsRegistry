import torch
import logging
import sys
import os
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer

# ==========================================================
# Configuration
# ==========================================================

MAX_BATCH_SIZE = 256
CONTEXT_PREFIX = "laite: "
EMBEDDING_BATCH_SIZE = 100

# --- Opus MT Model for translation (Fine-tuned or original) ---
fine_tuned_opus_mt_id = os.getenv("FINE_TUNED_OPUS_MT_ID")
opus_mt_model_name = fine_tuned_opus_mt_id if fine_tuned_opus_mt_id else "Helsinki-NLP/opus-mt-fi-en"
sanitized_model_name = opus_mt_model_name.replace("/", "_")

# Model paths
TRANSLATION_MODEL_PATH = f"/app/models/{sanitized_model_name}"
EMBEDDING_MODEL_FI_PATH = "/app/models/sbert-uncased-finnish-paraphrase"
EMBEDDING_MODEL_EN_PATH = "/app/models/all-MiniLM-L6-v2"

# ==========================================================
# Logging setup
# ==========================================================

log_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(log_formatter)
logger.addHandler(handler)

# ==========================================================
# CPU and memory optimization settings
# ==========================================================

torch.set_grad_enabled(False)

torch.set_num_threads(3)  # Adjust based on available cores
# Limit thread usage to prevent memory bloat
os.environ["OMP_NUM_THREADS"] = "3"
os.environ["MKL_NUM_THREADS"] = "3"

# ==========================================================
# Load Translation Model
# ==========================================================
translation_tokenizer = MarianTokenizer.from_pretrained(
    TRANSLATION_MODEL_PATH, 
    local_files_only=True
)
translation_model = MarianMTModel.from_pretrained(
    TRANSLATION_MODEL_PATH, 
    local_files_only=True
)

# Quantize the translation model
translation_model = torch.quantization.quantize_dynamic(
    translation_model, 
    {torch.nn.Linear, torch.nn.LSTM, torch.nn.GRU}, 
    dtype=torch.qint8
)
translation_model.eval()

# ==========================================================
# Load Embedding Models
# ==========================================================
embedding_model_fi = SentenceTransformer(
    EMBEDDING_MODEL_FI_PATH, 
    local_files_only=True,
    device='cpu'
)
embedding_model_en = SentenceTransformer(
    EMBEDDING_MODEL_EN_PATH, 
    local_files_only=True,
    device='cpu'
)

embedding_model_fi.eval()
embedding_model_en.eval()
