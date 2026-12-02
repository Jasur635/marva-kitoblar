from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User

from .models import Category, Comment, Product


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.books = Category.objects.create(name_uz="Kitoblar")
        cls.fiction = Category.objects.create(name_uz="Badiiy adabiyot", parent=cls.books)
        cls.book = Product.objects.create(
            category=cls.fiction, title_uz="Ötkan kunlar", title_ru="Минувшие дни",
            author="Abdulla Qodiriy", description_uz="Roman",
        )
        cls.hidden = Product.objects.create(category=cls.fiction, title_uz="Yaşirin", is_published=False)
        cls.user = User.objects.create_user("kitobxon", password="kitob2026")

    def setUp(self):
        cache.clear()

    def test_slug_is_generated_from_new_alphabet(self):
        self.assertEqual(self.book.slug, "otkan-kunlar")
        self.assertEqual(self.fiction.slug, "badiiy-adabiyot")

    def test_home_page(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Ötkan kunlar")
        self.assertNotContains(response, "Yaşirin")

    def test_parent_category_includes_children(self):
        response = self.client.get(self.books.get_absolute_url())
        self.assertContains(response, "Ötkan kunlar")

    def test_search(self):
        response = self.client.get(reverse("catalog:list"), {"q": "Qodiriy"})
        self.assertContains(response, "Ötkan kunlar")

    def test_hidden_product_returns_404(self):
        response = self.client.get(self.hidden.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_russian_title(self):
        response = self.client.get("/ru" + self.book.get_absolute_url())
        self.assertContains(response, "Минувшие дни")

    def test_anonymous_cannot_comment(self):
        response = self.client.post(self.book.get_absolute_url(), {"text": "Ajoyib kitob"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Comment.objects.exists())

    def test_user_can_comment_and_delete_own_comment(self):
        self.client.force_login(self.user)
        self.client.post(self.book.get_absolute_url(), {"text": "Ajoyib kitob"})
        comment = Comment.objects.get()
        self.assertEqual(comment.user, self.user)
        self.client.post(reverse("catalog:comment_delete", args=[comment.pk]))
        self.assertFalse(Comment.objects.exists())

    def test_cannot_delete_others_comment(self):
        other = User.objects.create_user("boshqa", password="kitob2026")
        comment = Comment.objects.create(product=self.book, user=other, text="Salom")
        self.client.force_login(self.user)
        response = self.client.post(reverse("catalog:comment_delete", args=[comment.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_comment_rate_limit(self):
        self.client.force_login(self.user)
        for i in range(7):
            self.client.post(self.book.get_absolute_url(), {"text": f"Izoh {i}"})
        self.assertEqual(Comment.objects.count(), 5)


class LanguageSwitchTests(TestCase):
    def switch(self, lang, next_url):
        return self.client.post(reverse("set_language"), {"language": lang, "next": next_url})

    def test_from_uzbek_to_english(self):
        self.assertRedirects(self.switch("en", "/catalog/?q=kitob"), "/en/catalog/?q=kitob", fetch_redirect_response=False)

    def test_from_english_to_russian(self):
        self.assertRedirects(self.switch("ru", "/en/catalog/"), "/ru/catalog/", fetch_redirect_response=False)

    def test_from_english_back_to_uzbek(self):
        self.assertRedirects(self.switch("uz", "/en/"), "/", fetch_redirect_response=False)
        self.assertRedirects(self.switch("uz", "/ru/catalog/item/boburnoma/"), "/catalog/item/boburnoma/",
                             fetch_redirect_response=False)

    def test_external_next_is_ignored(self):
        self.assertRedirects(self.switch("ru", "https://evil.example/"), "/ru/", fetch_redirect_response=False)
