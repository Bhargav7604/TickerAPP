from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve

from . import views

urlpatterns = [
    path("", views.index, name="index"),
]

if settings.DEBUG:
    # Local runs only: the React build's root files (on the live site nginx serves them). Without this the app's
    # offline helper /sw.js and the icons answer 404 on a local server.
    urlpatterns.append(re_path(
        r"^(?P<path>sw\.js|site\.webmanifest|robots\.txt|favicon\.(?:ico|svg)|apple-touch-icon\.png|android-chrome-\d+x\d+\.png"
        r"|maskable-icon-\d+x\d+\.png|samatryx-link-preview\.png)$",
        serve, {"document_root": settings.BASE_DIR / "frontend" / "gui" / "build"}))
