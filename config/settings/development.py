from .base import *

DEBUG = True

ALLOWED_HOSTS = [
    "127.0.0.1",
    "localhost",
    "192.168.240.60",
    "192.168.34.119",
    "192.168.149.60",
    "192.168.1.6",
    "192.168.1.4",
    "192.168.166.60",
    "192.168.113.60",
    "192.168.1.2",
    "192.168.26.60",
    "192.168.3.60",
    "192.168.120.60",
    "192.168.17.60",
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}