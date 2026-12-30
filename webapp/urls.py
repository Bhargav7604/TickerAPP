"""webapp URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

from backend import index_desk

urlpatterns = [
    path("admin/research-analyst/", admin.site.admin_view(index_desk.admin_frame), name="internal_page_frame"),
    path("backend/research-analyst", index_desk.research_page, name="internal_page"),
    path("index-desk.html", index_desk.public_page, name="index_desk"),
    path("admin/", admin.site.urls),
    path("", include("frontend.urls")),
    path("api/", include("backend.urls"))
]
