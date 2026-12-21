from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve

from . import views
from .public_pages import views as public
from .public_pages.content import all_pages

urlpatterns = [
    path("", views.index, name="index"),
    # The public website (21 Dec 2026): server-rendered so search engines and AI answer engines can read it.
    path("sitemap.xml", public.sitemap, name="sitemap"),
    path("robots.txt", public.robots, name="robots"),
    path("unsubscribe/<str:token>/", public.unsubscribe, name="unsubscribe"),
    path("api/site-config/", public.site_config, name="site_config"),
    *[path(hub.lstrip("/"), public.hub, {"path": hub}, name=f"hub-{hub.strip('/')}") for hub in public.HUBS if public.hub_pages(hub)],
    *[path(page["path"].lstrip("/"), public.page, {"path": page["path"]}) for page in all_pages() if page["path"] != "/"],
]

if settings.DEBUG:
    # Local runs only: the React build's root files (on the live site nginx serves them). Without this the app's
    # offline helper /sw.js and the icons answer 404 on a local server.
    urlpatterns.append(re_path(
        r"^(?P<path>sw\.js|site\.webmanifest|favicon\.(?:ico|svg)|apple-touch-icon\.png|android-chrome-\d+x\d+\.png"
        r"|maskable-icon-\d+x\d+\.png|samatryx-link-preview\.png)$",
        serve, {"document_root": settings.BASE_DIR / "frontend" / "gui" / "build"}))
