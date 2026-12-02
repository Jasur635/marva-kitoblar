from .models import SiteSettings


def site(request):
    """Har bir sahifaga sayt sozlamalarini uzatadi."""
    if not hasattr(request, "_marva_site_settings"):
        request._marva_site_settings = SiteSettings.load()
    return {"site_settings": request._marva_site_settings}
