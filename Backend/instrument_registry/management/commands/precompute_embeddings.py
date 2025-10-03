from django.core.management.base import BaseCommand
from instrument_registry.models import Instrument
from sentence_transformers import SentenceTransformer

class Command(BaseCommand):
    help = 'Pre-computes and stores embeddings for all instruments'

    def handle(self, *args, **options):
        model = SentenceTransformer("TurkuNLP/sbert-uncased-finnish-paraphrase")
        instruments = Instrument.objects.all()
        for instrument in instruments:
            embedding = model.encode(instrument.tuotenimi)
            instrument.embedding = embedding
            instrument.save()
        self.stdout.write(self.style.SUCCESS('Successfully pre-computed embeddings for all instruments.'))
