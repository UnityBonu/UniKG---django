"""Smoke tests: the main pages open, and private pages require login.

Run them with:  python manage.py test
"""
from django.test import TestCase

from catalog.models import Institution


class PublicPagesTests(TestCase):
    """Pages anyone can open must answer 200 OK."""

    PUBLIC_URLS = [
        "/",
        "/grants/",
        "/universities/",
        "/colleges/",
        "/programs/",
        "/compare/",
        "/blog/",
        "/tools/",
        "/tools/match/",
        "/tools/career/",
        "/tools/cost/",
        "/tools/prep/",
        "/accounts/",
    ]

    def test_public_pages_open(self):
        for url in self.PUBLIC_URLS:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_university_detail_page(self):
        Institution.objects.create(kind="uni", slug="test-uni", abbr="TU", name_ru="Тестовый университет")
        response = self.client.get("/universities/test-uni/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тестовый университет")

    def test_unknown_university_is_404(self):
        response = self.client.get("/universities/does-not-exist/")
        self.assertEqual(response.status_code, 404)


class LoginRequiredTests(TestCase):
    """The personal cabinet must not be visible without logging in."""

    def test_private_pages_redirect_to_login(self):
        for url in ["/cabinet/", "/cabinet/applications/", "/cabinet/documents/", "/accounts/profile/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith("/accounts/"))
