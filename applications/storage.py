from django.conf import settings
from django.core.files.storage import FileSystemStorage


def get_private_storage():
    return FileSystemStorage(location=str(settings.PRIVATE_MEDIA_ROOT), base_url=settings.PRIVATE_MEDIA_URL)
