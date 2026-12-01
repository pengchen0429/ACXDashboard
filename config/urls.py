"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView
from django.conf import settings
from django.conf.urls.static import static
from apps.dashboard.views import PRODUCTION_AREAS, today_production
from apps.productionplan.views import production_time, trace_output

urlpatterns = [
    path('admin/', admin.site.urls),
    path('favicon.ico', RedirectView.as_view(url=settings.STATIC_URL + 'favicon/autoliv.ico', permanent=False)),
    path('', TemplateView.as_view(template_name='dashboard/index.html'), name='dashboard'),
    path('dashboard/production/', TemplateView.as_view(template_name='dashboard/production_detail.html', extra_context={'production_areas': PRODUCTION_AREAS}), name='dashboard-production'),
    path('dashboard/today-production/', today_production, name='dashboard-today-production'),
    path('briefing/', include('apps.briefing.urls')),
    path('equipment/', include('apps.equipment.urls')),
    path('dyecontrol/', include('apps.dyecontrol.urls')),
    path('analytics/', include('apps.analytics.urls')),
    path('dpmu/', include('apps.dpmu.urls')),
    path('copdata/', include('apps.copdata.urls')),
    path('dispatch/', include('apps.dispatch.urls')),
    path('complaint/', include('apps.complaint.urls')),
    path('productionplan/', TemplateView.as_view(template_name='productionplan/productionplan.html'), name='productionplan'),
    path('productionplan/trace-output/', trace_output, name='productionplan-trace-output'),
    path('productionplan/time/', production_time, name='production-time'),
    path('', include('apps.accounts.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.STATIC_URL,
        document_root=settings.STATIC_ROOT
    )

