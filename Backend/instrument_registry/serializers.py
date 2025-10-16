from rest_framework import serializers
from .models import Instrument, RegistryUser
import requests

# Default instrument serializer for views and such.
class InstrumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Instrument
<<<<<<< HEAD
        exclude = ['embedding_fi', 'embedding_en']

    def create(self, validated_data):
        instrument = Instrument.objects.create(**validated_data)
        self.update_embeddings(instrument)
        return instrument
    #TODO handle tuotenimi_en update
    def update(self, instance, validated_data):
        instrument = super().update(instance, validated_data)
        if 'tuotenimi' in validated_data:
            self.update_embeddings(instrument)
        return instrument

<<<<<<< HEAD
    # TODO: make asynchronic
=======
>>>>>>> 8332755 (Wokring backend for english/finnish semantic search)
    def update_embeddings(self, instrument):
        try:
            response = requests.post("http://semantic-search-service:8001/process", json={"text": instrument.tuotenimi})
            if response.status_code == 200:
                data = response.json()
                instrument.tuotenimi_en = data['translated_text']
                instrument.embedding_fi = data['embedding_fi']
                instrument.embedding_en = data['embedding_en']
                instrument.save()
        except requests.exceptions.RequestException as e:
            # Handle connection errors here
            print(f"Error connecting to semantic search service: {e}")
<<<<<<< HEAD
=======
        exclude = ['embedding']
>>>>>>> 5368918 (precomputed vectors in pgvector field)
=======
>>>>>>> 8332755 (Wokring backend for english/finnish semantic search)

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
