from rest_framework import serializers
from .models import Instrument, RegistryUser
import requests

# Default instrument serializer for views and such.
class InstrumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrument
        exclude = ['embedding_fi', 'embedding_en']

    def create(self, validated_data):
        instrument = Instrument.objects.create(**validated_data)
        # TODO: Check for existing embeddings and translation for instrument with same name
        self.translate_and_update_embeddings(instrument)
        instrument.save()
        return instrument
    
    def update(self, instance, validated_data):
        # Get the original values before any changes are made
        original_tuotenimi = instance.tuotenimi
        original_tuotenimi_en = instance.tuotenimi_en

        # Manually update the instance with all validated data
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Determine what fields changed
        tuotenimi_changed = instance.tuotenimi != original_tuotenimi
        tuotenimi_en_changed = instance.tuotenimi_en != original_tuotenimi_en

        # TODO: Check for existing embeddings and translation for instrument with same name

        # Update embeddings and translations depending on which fields changed
        if tuotenimi_changed and tuotenimi_en_changed:
            self.update_embedding_fi(instance)
            self.update_embedding_en(instance)
        elif tuotenimi_changed:
            # If only finnish tuotenimi changed, make translation automatically and update both embeddings
            self.translate_and_update_embeddings(instance)
        elif tuotenimi_en_changed:
            self.update_embedding_en(instance)
        
        instance.save()
        return instance

    def translate_and_update_embeddings(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/process", json={"text": instrument.tuotenimi})
            if response.status_code == 200:
                data = response.json()
                instrument.tuotenimi_en = data['translated_text']
                instrument.embedding_fi = data['embedding_fi']
                instrument.embedding_en = data['embedding_en']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")

    def update_embedding_fi(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/embed_fi", json={"text": instrument.tuotenimi})
            if response.status_code == 200:
                data = response.json()
                instrument.embedding_fi = data['embedding']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")

    def update_embedding_en(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/embed_en", json={"text": instrument.tuotenimi_en})
            if response.status_code == 200:
                data = response.json()
                instrument.embedding_en = data['embedding']
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")
    

# Instrument serializer for CSV import/export.
class InstrumentCSVSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrument
        exclude = ['id']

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
