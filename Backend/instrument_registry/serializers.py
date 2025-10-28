from rest_framework import serializers
from .models import Instrument, RegistryUser
import requests

# Default instrument serializer for views and such.
class InstrumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrument
        exclude = ['embedding_fi', 'embedding_en']

    def create(self, validated_data):
        tuotenimi = validated_data.get('tuotenimi', '').lower()
        
        # Check if another instrument with same name already exists
        existing = self._find_existing_translation(tuotenimi)
        
        if existing:
            # Reuse existing translation and embeddings
            validated_data['tuotenimi_en'] = existing.tuotenimi_en
            validated_data['embedding_fi'] = existing.embedding_fi
            validated_data['embedding_en'] = existing.embedding_en
            return Instrument.objects.create(**validated_data)
        else:
            # New unique name, translate and generate embeddings
            instrument = Instrument(**validated_data)
            self._translate_and_update_embeddings(instrument)
            instrument.save()
            return instrument
    
    def update(self, instance, validated_data):
        # Get the original values before any changes are made
        original_tuotenimi = instance.tuotenimi
        original_tuotenimi_en = instance.tuotenimi_en

        # Manually update the instance with all validated data
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        #TODO: If tuotenimi_en in changed, update all items with same name?

        # Determine what fields changed
        tuotenimi_changed = instance.tuotenimi != original_tuotenimi
        tuotenimi_en_changed = instance.tuotenimi_en != original_tuotenimi_en

        # Update embeddings and translations depending on which fields changed
        if tuotenimi_changed and tuotenimi_en_changed:
            self._update_embedding_fi(instance)
            self._update_embedding_en(instance)
        elif tuotenimi_changed:
            # Finnish name changed - check for existing translation first
            existing = self._find_existing_translation(instance.tuotenimi)
            if existing:
                instance.tuotenimi_en = existing.tuotenimi_en
                instance.embedding_fi = existing.embedding_fi
                instance.embedding_en = existing.embedding_en
            else:
                # New name - translate it
                self._translate_and_update_embeddings(instance)
        elif tuotenimi_en_changed:
            self._update_embedding_en(instance)
        
        instance.save()
        return instance

    def _translate_and_update_embeddings(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/process", json={"text": instrument.tuotenimi})
            if response.status_code == 200:
                data = response.json()
                instrument.tuotenimi_en = data['translated_text']
                instrument.embedding_fi = data['embedding_fi']
                instrument.embedding_en = data['embedding_en']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")

    def _update_embedding_fi(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/embed_fi", json={"text": instrument.tuotenimi})
            if response.status_code == 200:
                data = response.json()
                instrument.embedding_fi = data['embedding']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")

    def _update_embedding_en(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/embed_en", json={"text": instrument.tuotenimi_en})
            if response.status_code == 200:
                data = response.json()
                instrument.embedding_en = data['embedding']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")

    def _find_existing_translation(self, tuotenimi):
        """Check if translation already exists for this name"""
        return Instrument.objects.filter(
            tuotenimi__iexact=tuotenimi
        ).exclude(
            tuotenimi_en__in=["", "Translation Failed"]
        ).first()


# Instrument serializer for CSV import/export.
class InstrumentCSVSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrument
        exclude = ['id', 'embedding_fi', 'embedding_en']

# User serializer
class RegistryUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegistryUser
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
        }

    def update(self, instance, validated_data):
        instance.email = validated_data.get('email', instance.email)
        instance.full_name = validated_data.get('full_name', instance.full_name)
        instance.is_staff = validated_data.get('is_staff', instance.is_staff)
        instance.is_superuser = validated_data.get('is_superuser', instance.is_superuser)
        password = validated_data.get('password', None)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

    def create(self, validated_data):
        user = RegistryUser.objects.create(**validated_data)
        user.set_password(user.password)
        user.save()
        return user