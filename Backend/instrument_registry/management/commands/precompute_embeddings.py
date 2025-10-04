from django.core.management.base import BaseCommand
from instrument_registry.models import Instrument
<<<<<<< HEAD
<<<<<<< HEAD
import requests
from django.db import transaction
from django.db.models import Q

class Command(BaseCommand):
    help = 'Pre-computes and stores embeddings and translations for all instruments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of instruments to process in a single batch.'
        )
        # Might be useful for model update or data corruption
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force re-processing of all instruments, even if already processed.'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        force_reprocess = options['force']

        if force_reprocess:
            self.stdout.write(self.style.WARNING('Forcing re-processing of all instruments.'))
            instruments_queryset = Instrument.objects.all()
        else:
            # Filter out instruments that have already been successfully processed
            instruments_queryset = Instrument.objects.filter(
                Q(tuotenimi_en__in=["", "Translation Failed"]) |
                Q(embedding_fi__isnull=True) |
                Q(embedding_en__isnull=True)
            )
            self.stdout.write(self.style.SUCCESS('Processing only instruments that need translation/embedding.'))

        instruments = list(instruments_queryset)  # Fetch filtered instruments into memory
        total_instruments_to_process = len(instruments)
        
        # Create a cache for unique Finnish product names
        translation_cache = {}
        
        self.stdout.write(self.style.SUCCESS(f'Starting to process {total_instruments_to_process} instruments in batches of {batch_size}.'))

        for i in range(0, total_instruments_to_process, batch_size):
            batch = instruments[i:i + batch_size]
            batch_tuotenimi_map = {instrument.tuotenimi.lower(): instrument for instrument in batch}
            unique_tuotenimi_in_batch = list(batch_tuotenimi_map.keys())
            
            texts_to_process = []

            for tuotenimi in unique_tuotenimi_in_batch:
                instrument = batch_tuotenimi_map[tuotenimi]
                
                # Check if translation and embeddings are already in cache or database for this tuotenimi
                if tuotenimi in translation_cache:
                    pass  # Already cached, will be applied below
                else:
                    # Check if another instrument with the same tuotenimi already has valid data
                    existing_instrument_with_translation = Instrument.objects.filter(
                        tuotenimi__iexact=tuotenimi
                    ).exclude(
                        tuotenimi_en__in=["", "Translation Failed"]
                    ).exclude(
                        embedding_fi__isnull=True
                    ).exclude(
                        embedding_en__isnull=True
                    ).first()

                    if existing_instrument_with_translation:
                        translated_text = existing_instrument_with_translation.tuotenimi_en
                        embedding_fi = existing_instrument_with_translation.embedding_fi
                        embedding_en = existing_instrument_with_translation.embedding_en
                        translation_cache[tuotenimi] = (translated_text, embedding_fi, embedding_en)
                    else:
                        texts_to_process.append(tuotenimi)
                        
            if texts_to_process:
                try:
                    response = requests.post("http://semantic-search-service:8001/process_batch", json={"texts": texts_to_process})
                    if response.status_code == 200:
                        batch_results = response.json()
                        for text, result in zip(texts_to_process, batch_results):
                            translated_text = result['translated_text']
                            embedding_fi = result['embedding_fi']
                            embedding_en = result['embedding_en']
                            translation_cache[text] = (translated_text, embedding_fi, embedding_en)
                    else:
                        self.stdout.write(self.style.ERROR(f'Error processing batch - Service returned status {response.status_code}'))
                        for text in texts_to_process:
                            translation_cache[text] = ("Translation Failed", None, None)
                except requests.exceptions.RequestException as e:
                    self.stdout.write(self.style.ERROR(f'Error connecting to semantic search service for batch: {e}'))
                    for text in texts_to_process:
                        translation_cache[text] = ("Translation Failed", None, None)

            instruments_to_update = []
            for instrument in batch:
                tuotenimi = instrument.tuotenimi.lower()
                translated_text, embedding_fi, embedding_en = translation_cache.get(tuotenimi, ("Translation Failed", None, None))
                
                instrument.tuotenimi_en = translated_text
                instrument.embedding_fi = embedding_fi
                instrument.embedding_en = embedding_en
                instruments_to_update.append(instrument)
            
            with transaction.atomic():
                Instrument.objects.bulk_update(instruments_to_update, ['tuotenimi_en', 'embedding_fi', 'embedding_en'])
                self.stdout.write(self.style.SUCCESS(f'Batch {i//batch_size + 1}/{(total_instruments_to_process + batch_size - 1)//batch_size} processed and updated.'))
            
        self.stdout.write(self.style.SUCCESS('Finished processing all instruments.'))
=======
from sentence_transformers import SentenceTransformer
=======
import requests
>>>>>>> 8332755 (Wokring backend for english/finnish semantic search)

class Command(BaseCommand):
    help = 'Pre-computes and stores embeddings and translations for all instruments'

    def handle(self, *args, **options):
        instruments = Instrument.objects.all()
        
        # Create a cache for unique Finnish product names
        translation_cache = {}

        for instrument in instruments:
            tuotenimi = instrument.tuotenimi
            
            # Check if translation and embeddings are already in cache or database for this tuotenimi
            if tuotenimi in translation_cache:
                translated_text, embedding_fi, embedding_en = translation_cache[tuotenimi]
                self.stdout.write(self.style.SUCCESS(f'Using cached data for: {tuotenimi}'))
            else:
                # Check if another instrument with the same tuotenimi already has valid data
                existing_instrument_with_translation = Instrument.objects.filter(
                    tuotenimi=tuotenimi
                ).exclude(
                    tuotenimi_en__in=["", "Translation Failed"]
                ).exclude(
                    embedding_fi__isnull=True
                ).exclude(
                    embedding_en__isnull=True
                ).first()

                if existing_instrument_with_translation:
                    translated_text = existing_instrument_with_translation.tuotenimi_en
                    embedding_fi = existing_instrument_with_translation.embedding_fi
                    embedding_en = existing_instrument_with_translation.embedding_en
                    self.stdout.write(self.style.SUCCESS(f'Using existing database data for: {tuotenimi}'))
                else:
                    # If not in cache or database, call the semantic search service
                    try:
                        response = requests.post("http://semantic-search-service:8001/process", json={"text": tuotenimi})
                        if response.status_code == 200:
                            data = response.json()
                            translated_text = data['translated_text']
                            embedding_fi = data['embedding_fi']
                            embedding_en = data['embedding_en']
                            self.stdout.write(self.style.SUCCESS(f'Successfully processed instrument: {tuotenimi}'))
                        else:
                            translated_text = "Translation Failed"
                            embedding_fi = None
                            embedding_en = None
                            self.stdout.write(self.style.ERROR(f'Error processing instrument: {tuotenimi} - Service returned status {response.status_code}'))
                    except requests.exceptions.RequestException as e:
                        translated_text = "Translation Failed"
                        embedding_fi = None
                        embedding_en = None
                        self.stdout.write(self.style.ERROR(f'Error connecting to semantic search service for {tuotenimi}: {e}'))
                
                # Store results in cache
                translation_cache[tuotenimi] = (translated_text, embedding_fi, embedding_en)

            # Update the current instrument
            instrument.tuotenimi_en = translated_text
            instrument.embedding_fi = embedding_fi
            instrument.embedding_en = embedding_en
            instrument.save()
<<<<<<< HEAD
        self.stdout.write(self.style.SUCCESS('Successfully pre-computed embeddings for all instruments.'))
>>>>>>> 5368918 (precomputed vectors in pgvector field)
=======
            
        self.stdout.write(self.style.SUCCESS('Finished processing all instruments.'))
>>>>>>> 8332755 (Wokring backend for english/finnish semantic search)
