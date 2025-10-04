"""
Test settings.
"""

from .base import *

SECRET_KEY = env("SECRET_KEY")
DEBUG = True
ALLOWED_HOSTS = []
