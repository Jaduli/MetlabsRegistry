# Use an official Python runtime as a parent image
FROM python:3.13-slim

# Set the working directory in the container
WORKDIR /app

# Copy the dependencies file to the working directory
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt

# Create a directory for models
RUN mkdir -p /app/models

# Download translation model tokenizer
RUN python -c "from transformers import MarianTokenizer; MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-fi-en').save_pretrained('/app/models/opus-mt-fi-en')"

# Download translation model
RUN python -c "from transformers import MarianMTModel; MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-fi-en').save_pretrained('/app/models/opus-mt-fi-en')"

# Download Finnish embedding model
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('TurkuNLP/sbert-uncased-finnish-paraphrase').save_pretrained('/app/models/sbert-uncased-finnish-paraphrase')"

# Download English embedding model
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2').save_pretrained('/app/models/all-MiniLM-L6-v2')"

# Copy the content of the local src directory to the working directory
COPY . .

# Command to run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
