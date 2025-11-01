from instrument_registry.models import Instrument, RegistryUser, InviteCode
from instrument_registry.serializers import InstrumentSerializer, InstrumentCSVSerializer, RegistryUserSerializer
from instrument_registry.authentication import JSONAuthentication
from instrument_registry.permissions import IsSameUserOrReadOnly
from instrument_registry.util import model_to_csv
from rest_framework.views import APIView
from rest_framework import viewsets, generics, permissions
from rest_framework.response import Response
from knox import views as knox_views
from knox.auth import TokenAuthentication
from django.http import HttpResponse
from datetime import datetime
from shutil import copyfileobj
from knox.views import LoginView as KnoxLoginView
from django.db.models import Q
from pgvector.django import CosineDistance
import requests
from lingua import Language, LanguageDetectorBuilder
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

# Custom authentication class to handle login tokens in HttpOnly cookies
class CookieTokenAuthentication(TokenAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get('Authorization')
        if not token:
            return None
        else:
            return self.authenticate_credentials(token.encode('utf-8'))

"""
Instrument related views
"""
# This view returns all of the instruments in the database.
class InstrumentList(generics.ListCreateAPIView):
    queryset = Instrument.objects.defer('embedding_fi', 'embedding_en')
    serializer_class = InstrumentSerializer
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

# This view returns a single instrument.
class InstrumentDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Instrument.objects.defer('embedding_fi', 'embedding_en')
    serializer_class = InstrumentSerializer
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

# This view returns the history of a single instrument.
class InstrumentHistory(generics.RetrieveAPIView):
    queryset = Instrument.objects.defer('embedding_fi', 'embedding_en')
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def retrieve(self, request, *args, **kwargs):
        instrument = self.get_object()
        
        history_records = list(instrument.history.all().order_by('history_date'))

        if not history_records:
            return Response([])

        first_record = history_records[0]
        changes = []
        # Add first record as creation event
        changes.append({
            'history_date': first_record.history_date,
            'history_user': first_record.history_user.full_name if first_record.history_user else first_record.history_username,
            'history_type': first_record.get_history_type_display(),
            'changes': [
                {'field': f.name, 'old': None, 'new': getattr(first_record, f.name)}
                for f in first_record.instance._meta.get_fields()
                if f.concrete and not f.many_to_many and not f.auto_created and f.name != 'embedding_fi' and f.name != 'embedding_en'

            ]
        })
        
        # Compare consecutive records and add diffs
        for i in range(len(history_records) - 1):
            current = history_records[i]
            next_record = history_records[i + 1]
            
            delta = next_record.diff_against(current)
            changes.append({
                'history_date': next_record.history_date,
                'history_user': next_record.history_user.full_name if next_record.history_user else next_record.history_username,
                'history_type': next_record.get_history_type_display(),
                'changes': [
                    {
                        'field': change.field,
                        'old': change.old,
                        'new': change.new
                    } for change in delta.changes
                ]
            })
        
        return Response(changes)

# This returns all the instruments that match the given filter
class InstrumentValueSet(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get(self, request, field_name):
        field_names = [f.name for f in Instrument._meta.get_fields()]
        if field_name not in field_names:
            return Response({'message': 'no such field'}, status=400)
        unique_values = set()
        instruments = Instrument.objects.defer('embedding_fi', 'embedding_en')
        for i in instruments:
            unique_values.add(getattr(i, field_name))
        return Response({'data': list(unique_values)})

# This view returns all the data in Instrument table as a csv file.
class InstrumentCSV(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get(self, request):
        now = datetime.now().strftime('%G-%m-%d')
        filename = 'laiterekisteri_' + now + '.csv'
        source = model_to_csv(InstrumentCSVSerializer, Instrument.objects.defer('embedding_fi', 'embedding_en'))
        response = HttpResponse(content_type='text/csv', headers={'Content-Disposition': f'attachment; filename="{filename}"'})
        copyfileobj(source, response)
        return response

SEMANTIC_SERVICE_BASE_URL = "http://semantic-search-service:8001"
SEMANTIC_SERVICE_PROCESS_ENDPOINT = f"{SEMANTIC_SERVICE_BASE_URL}/process"
SEMANTIC_SERVICE_EMBED_EN_ENDPOINT = f"{SEMANTIC_SERVICE_BASE_URL}/embed_en"

LANGUAGE_DETECTOR = LanguageDetectorBuilder.from_languages(
    Language.ENGLISH,
    Language.FINNISH
).build()

ENGLISH_CONFIDENCE_MIN = 0.60
CONFIDENCE_MARGIN = 0.10

def should_translate_to_english(text: str) -> bool:
    """
    Decide whether to route the query through the Finnish->English translation step.
    We translate unless the detector is clearly confident the text is already English.
    """
    if not text:
        return True

    confidence_map = {
        confidence.language: confidence.value
        for confidence in LANGUAGE_DETECTOR.compute_language_confidence_values(text)
    }

    english_conf = confidence_map.get(Language.ENGLISH, 0.0)
    finnish_conf = confidence_map.get(Language.FINNISH, 0.0)

    is_confident_english = (
        english_conf >= ENGLISH_CONFIDENCE_MIN and
        english_conf - finnish_conf >= CONFIDENCE_MARGIN
    )

    return not is_confident_english

class InstrumentSearch(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get(self, request):
        search_term = request.query_params.get('q', None)
        search_lang = request.query_params.get('lang')

        # Strip quotes if present
        if isinstance(search_lang, str):
            search_lang = search_lang.strip('"\'')

        if not search_term:
            return Response({'message': 'search term not provided'}, status=400)

        # Thresholds
        FINNISH_SIMILARITY_THRESHOLD = 0.20
        ENGLISH_SIMILARITY_THRESHOLD = 0.30

        try:
            
            embedding_field = 'embedding_en'
            threshold = ENGLISH_SIMILARITY_THRESHOLD
            
            if should_translate_to_english(search_term):
                response = requests.post(
                    SEMANTIC_SERVICE_PROCESS_ENDPOINT,
                    json={"text": search_term},
                    timeout=5.0
                )
                if response.status_code != 200:
                    return Response({'message': 'error from semantic search service'}, status=500)
                service_payload = response.json()
                search_embedding = service_payload.get('embedding_en')
            else:
                response = requests.post(
                    SEMANTIC_SERVICE_EMBED_EN_ENDPOINT,
                    json={"text": search_term},
                    timeout=5.0
                )
                if response.status_code != 200:
                    return Response({'message': 'error from semantic search service'}, status=500)
                service_payload = response.json()
                search_embedding = service_payload.get('embedding')
            
            if not search_embedding:
                return Response({'message': 'could not generate embedding for search term'}, status=500)
            
            # Start with base queryset
            instruments = Instrument.objects.annotate(
                distance=CosineDistance(embedding_field, search_embedding)
            ).filter(distance__lt=threshold).defer('embedding_fi', 'embedding_en')

            instruments = instruments.order_by('distance')[:60]

            serializer = InstrumentSerializer(instruments, many=True)
            return Response(serializer.data)

        except requests.exceptions.RequestException as e:
            print(f"Error connecting to semantic search service: {e}")
            return Response({'message': 'could not connect to semantic search service'}, status=500)



class ServiceValueSet(APIView):
    authentication_classes = [CookieTokenAuthentication]  # Add your authentication if needed
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        queryset = Instrument.objects.filter(
            Q(huoltosopimus_loppuu__isnull=False) | 
            Q(seuraava_huolto__isnull=False) | 
            Q(edellinen_huolto__isnull=False)
        ).defer('embedding_fi', 'embedding_en')
        serializer = InstrumentSerializer(queryset, many=True)
        return Response(serializer.data)

"""
User related views
"""

# This view returns all the users.
class UserList(generics.ListAPIView):
    queryset = RegistryUser.objects.all()
    serializer_class = RegistryUserSerializer
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

# This view returns a single user.
class UserDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = RegistryUser.objects.all()
    serializer_class = RegistryUserSerializer
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        # if the URL argument is 'me', return logged in user
        id = self.kwargs.get(self.lookup_field)
        if str(id) == 'me':
            return self.request.user
        # otherwise use default functionality (search by pk)
        return super().get_object()


"""
Authentication related views
"""

# This view creates an invite code and returns it.
class GenerateInviteCode(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        invite_code = InviteCode.objects.create()
        return Response({'invite_code': invite_code.code})

# This view allows for registering of new users using the invite code.        
class Register(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        invite_code = request.data.get('invite_code', None)
        validated = InviteCode.objects.validate_and_remove(invite_code)
        if validated:
            serializer = RegistryUserSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({'message': 'user registered'})
        else:
            return Response({'message': 'invite code invalid or missing'}, status=400)

# This view allows a logged in user to change their password.
class ChangePasswordView(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        user_id = request.data.get('id')
        new_password = request.data.get('new_password')
        
        try:
            user = RegistryUser.objects.get(pk=user_id)
        except RegistryUser.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=404)

        #try:
        #    validate_password(new_password, user=user)
        #except ValidationError as e:
        #    return Response({'errors': e.messages}, status=400)

        user.set_password(new_password)
        user.save()

        return Response({'detail': 'Password updated successfully.'})

# This view allows an admin user to add or remove admin rights to a user.
class ChangeAdminStatus(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not request.user.is_superuser: # only superusers can create new admins
            return Response({'detail': 'Not authorized.'}, status=403)

        user_id = request.data.get('id')

        try:
            user = RegistryUser.objects.get(pk=user_id)
        except RegistryUser.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=404)
        
        if user.is_superuser:
            user.is_staff = False
            user.is_superuser = False
            user.save()
            return Response({'message': 'Admin rights removed', 'newAdminStatus': False})

        else:
            user.is_staff = True
            user.is_superuser = True
            user.save()
            return Response({'message': 'Admin user created', 'newAdminStatus': True})

# This view allows an admin user to inactivate or activate a user.
class ChangeActiveStatus(APIView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not request.user.is_superuser: # only superusers can inactivate/activate users
            return Response({'detail': 'Not authorized.'}, status=403)

        user_id = request.data.get('id')

        try:
            user = RegistryUser.objects.get(pk=user_id)
        except RegistryUser.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=404)
        
        if user.is_active:
            user.is_active = False
            user.save()
            return Response({'message': 'User made inactive', 'newActiveStatus': False})

        else:
            user.is_active = True
            user.save()
            return Response({'message': 'User made active', 'newActiveStatus': True})

# These last views should be pretty self explanatory based on their names.
class Login(knox_views.LoginView):
    authentication_classes = [JSONAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, format=None):
        response = super().post(request, format=None)

        token = response.data.get('token')
        print("Token from Knox:", token)

        # Remove token from JSON response for added security
        response.data.pop('token', None)

        response.set_cookie(
            key='Authorization',
            value=token,
            httponly=True,
            #secure=True,        todo: Add secure=true and samesite for live build!!!
            #samesite='Strict',  
            max_age=2 * 60 * 60      # 2h, same as knox token
        )
        print("Set cookie with token:", token)
        return response

class Logout(knox_views.LogoutView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, format=None):
        response = super().post(request, format=None)

        # Delete the cookie
        response.delete_cookie('Authorization')
        return response

class LogoutAll(knox_views.LogoutAllView):
    authentication_classes = [CookieTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
