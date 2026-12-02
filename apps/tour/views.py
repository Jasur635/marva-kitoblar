from django.http import Http404
from django.shortcuts import render
from django.utils.translation import gettext as _

from apps.core.models import SiteSettings
from apps.core.translation import current_language
from apps.core.views import _path_for_language

from .models import TourHotspot, TourScene


def tour_enabled() -> bool:
    return SiteSettings.load().show_tour


def _hotspot_data(hotspot, active_ids):
    if hotspot.kind == TourHotspot.Kind.SCENE:
        if hotspot.target_scene_id not in active_ids:
            return None
        data = {"kind": "scene", "target": hotspot.target_scene_id}
        label = hotspot.label or hotspot.target_scene.title
    else:
        url = hotspot.target_url()
        if not url:
            return None
        if hotspot.kind == TourHotspot.Kind.LINK:
            url = _path_for_language(url, current_language())
        data = {"kind": "link", "url": url}
        label = hotspot.label or (hotspot.category.name if hotspot.category_id else "")
    data.update({"yaw": hotspot.yaw, "pitch": hotspot.pitch, "label": label})
    return data


def tour(request):
    if not tour_enabled():
        raise Http404
    scenes = list(
        TourScene.objects.active().prefetch_related("hotspots__target_scene", "hotspots__category")
    )
    active_ids = {s.pk for s in scenes}
    try:
        start = int(request.GET.get("scene", ""))
    except ValueError:
        start = None
    if start not in active_ids:
        start = scenes[0].pk if scenes else None

    config = {
        "start": start,
        "staff": request.user.is_staff,
        "labels": {
            "canvas": _("3D tour of the store. Drag to look around."),
            "zoomIn": _("Zoom in"),
            "zoomOut": _("Zoom out"),
            "turn": _("Turn around"),
            "gyro": _("Move the phone to look around"),
            "fullscreen": _("Full screen"),
            "loading": _("Loading..."),
            "error": _("The image could not be loaded."),
            "noWebgl": _("Your browser does not support 3D view."),
            "coords": _("Point:"),
        },
        "scenes": [
            {
                "id": s.pk,
                "title": s.title,
                "image": s.image.url,
                "orientation": s.orientation,
                "coverage": s.coverage,
                "yaw": s.initial_yaw,
                "pitch": s.initial_pitch,
                "hotspots": [d for d in (_hotspot_data(h, active_ids) for h in s.hotspots.all()) if d],
            }
            for s in scenes
        ],
    }
    return render(request, "tour/tour.html", {"scenes": scenes, "tour_config": config})
