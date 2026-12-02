from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.ratelimit import is_rate_limited

from .forms import CommentForm
from .models import Category, Comment, Product

PAGE_SIZE = 12


def _category_tree():
    roots = (
        Category.objects.filter(is_active=True, parent__isnull=True)
        .prefetch_related("children")
        .order_by("order", "name_uz")
    )
    return [
        {"category": root, "children": [c for c in root.children.all() if c.is_active]}
        for root in roots
    ]


def product_list(request, slug=None):
    products = Product.objects.published().with_comment_count().select_related("category")
    category = None
    if slug:
        category = get_object_or_404(Category, slug=slug, is_active=True)
        products = products.filter(category_id__in=category.descendant_ids())

    kind = request.GET.get("kind", "")
    if kind in Product.Kind.values:
        products = products.filter(kind=kind)
    else:
        kind = ""

    query = (request.GET.get("q") or "").strip()[:100]
    if query:
        products = products.filter(
            Q(title_uz__icontains=query)
            | Q(title_en__icontains=query)
            | Q(title_ru__icontains=query)
            | Q(author__icontains=query)
            | Q(description_uz__icontains=query)
        )

    page = Paginator(products, PAGE_SIZE).get_page(request.GET.get("page"))
    ancestors = category.ancestors() if category else []
    if ancestors:
        back_url = ancestors[-1].get_absolute_url()
    elif category or query or kind:
        back_url = reverse("catalog:list")
    else:
        back_url = reverse("core:home")
    return render(request, "catalog/product_list.html", {
        "page_obj": page,
        "products": page.object_list,
        "category": category,
        "ancestors": ancestors,
        "back_url": back_url,
        "tree": _category_tree(),
        "query": query,
        "kind": kind,
        "kinds": Product.Kind.choices,
    })


def product_detail(request, slug):
    queryset = Product.objects.select_related("category")
    if not request.user.is_staff:
        queryset = queryset.published()
    product = get_object_or_404(queryset, slug=slug)

    form = CommentForm()
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if is_rate_limited(f"comment:{request.user.pk}", limit=5, window_seconds=600):
            messages.error(request, _("You are commenting too often. Please wait a few minutes."))
            return redirect(f"{product.get_absolute_url()}#comments")
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.product = product
            comment.user = request.user
            comment.save()
            messages.success(request, _("Your comment has been published."))
            return redirect(f"{product.get_absolute_url()}#comments")

    comments = (
        product.comments.filter(is_visible=True).select_related("user").order_by("-created_at")
    )
    comments_page = Paginator(comments, 20).get_page(request.GET.get("page"))
    related = (
        Product.objects.published()
        .filter(category=product.category)
        .exclude(pk=product.pk)
        .with_comment_count()
        .select_related("category")[:4]
    )
    return render(request, "catalog/product_detail.html", {
        "product": product,
        "ancestors": product.category.ancestors() + [product.category],
        "comments_page": comments_page,
        "comment_total": comments_page.paginator.count,
        "form": form,
        "related": related,
        "back_url": product.category.get_absolute_url(),
    })


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment.objects.select_related("product"), pk=pk)
    if comment.user_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied
    product_url = comment.product.get_absolute_url()
    comment.delete()
    messages.success(request, _("The comment has been deleted."))
    return redirect(f"{product_url}#comments")
