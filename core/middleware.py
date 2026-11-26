from django.utils import translation

SUPPORTED = {"ru", "ky", "en"}


class SiteLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/admin/"):
            lang = "ru"
        else:
            lang = request.COOKIES.get("django_language")
            if lang not in SUPPORTED:
                lang = translation.get_language_from_request(request, check_path=False)
                if lang not in SUPPORTED:
                    lang = "ru"
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        response.headers.setdefault("Content-Language", lang)
        return response
