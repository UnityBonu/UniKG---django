from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Post


def post_list(request):
    qs = Post.objects.filter(is_published=True).select_related("category")
    cat = request.GET.get("cat", "")
    if cat:
        qs = qs.filter(category__slug=cat)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(title_ru__icontains=q) | Q(title_ky__icontains=q) | Q(title_en__icontains=q) |
                       Q(excerpt_ru__icontains=q) | Q(excerpt_ky__icontains=q) | Q(excerpt_en__icontains=q))
    page = Paginator(qs, 9).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "blog/list.html", {
        "page": page, "categories": Category.objects.all(), "cat": cat, "q": q, "qs_base": params.urlencode(),
    })


def post_detail(request, slug):
    post = get_object_or_404(Post.objects.select_related("category"), slug=slug, is_published=True)
    related = []
    if post.category_id:
        related = list(Post.objects.filter(is_published=True, category_id=post.category_id)
                       .exclude(pk=post.pk).select_related("category")[:3])
    if len(related) < 3:
        skip = [p.pk for p in related] + [post.pk]
        related += list(Post.objects.filter(is_published=True).exclude(pk__in=skip)
                        .select_related("category")[:3 - len(related)])
    body, fallback = post.body_for()
    return render(request, "blog/detail.html", {"post": post, "related": related, "body": body, "body_fallback": fallback})
