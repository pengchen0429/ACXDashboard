from django.urls import path

from . import views


urlpatterns = [
	path('', views.dyecontrol, name='dyecontrol'),
	path('overview/', views.dyecontrol_overview, name='dyecontrol-overview'),
	path('process-parameters/', views.process_requirements, name='dyecontrol-process'),
	path('parameter-comparison/', views.parameter_comparison, name='dyecontrol-comparison'),
	path('inspection-history/', views.dyecontrol_inspection_history, name='dyecontrol-inspection-history'),
]
