from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static

from blog.models import Post
from catalog.models import Institution

from .models import FAQ, DocRequirement, Grant


def home(request):
    unis = Institution.objects.filter(kind="uni", is_published=True)
    logos = [u for u in unis.exclude(logo="")[:10]]
    ctx = {
        "uni_count": unis.count(),
        "col_count": Institution.objects.filter(kind="col", is_published=True).count(),
        "logos": logos,
        "news": Post.objects.filter(is_published=True).select_related("category")[:3],
        "faqs": FAQ.objects.filter(is_published=True),
        "doc_rows": DocRequirement.objects.filter(scope="uni"),
    }
    return render(request, "core/home.html", ctx)


def grants(request):
    return render(request, "core/grants.html", {"grants": Grant.objects.filter(is_published=True)})


def offline(request):
    return render(request, "core/offline.html")


def manifest(request):
    data = {
        "name": "UniKG",
        "short_name": "UniKG",
        "description": "Платформа для абитуриентов Кыргызстана",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#f3faf5",
        "theme_color": "#16a34a",
        "icons": [{"src": static("img/logo.svg"), "sizes": "any", "type": "image/svg+xml", "purpose": "any"}],
    }
    return JsonResponse(data, content_type="application/manifest+json")


def service_worker(request):
    path = settings.BASE_DIR / "static" / "js" / "sw.js"
    body = path.read_text(encoding="utf-8")
    resp = HttpResponse(body, content_type="application/javascript")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp
