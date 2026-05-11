from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'machines', views.MachineViewSet, basename='api-machine')
router.register(r'maintenances', views.MaintenanceViewSet, basename='api-maintenance')
router.register(r'complaints', views.ComplaintViewSet, basename='api-complaint')
router.register(r'directories', views.DirectoryViewSet, basename='api-directory')

urlpatterns = [
    # Public
    path('', views.home, name='home'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Machines
    path('machines/new/', views.machine_create, name='machine_create'),
    path('machines/<int:pk>/', views.machine_detail, name='machine_detail'),
    path('machines/<int:pk>/edit/', views.machine_edit, name='machine_edit'),
    path('machines/<int:pk>/delete/', views.machine_delete, name='machine_delete'),

    # Maintenance
    path('maintenance/new/', views.maintenance_create, name='maintenance_create'),
    path('maintenance/<int:pk>/', views.maintenance_detail, name='maintenance_detail'),
    path('maintenance/<int:pk>/edit/', views.maintenance_edit, name='maintenance_edit'),
    path('maintenance/<int:pk>/delete/', views.maintenance_delete, name='maintenance_delete'),

    # Complaints
    path('complaints/new/', views.complaint_create, name='complaint_create'),
    path('complaints/<int:pk>/', views.complaint_detail, name='complaint_detail'),
    path('complaints/<int:pk>/edit/', views.complaint_edit, name='complaint_edit'),
    path('complaints/<int:pk>/delete/', views.complaint_delete, name='complaint_delete'),

    # Directories (manager only)
    path('directories/', views.directory_list, name='directory_list'),
    path('directories/new/', views.directory_create, name='directory_create'),
    path('directories/<int:pk>/edit/', views.directory_edit, name='directory_edit'),
    path('directories/<int:pk>/delete/', views.directory_delete, name='directory_delete'),

    # API
    path('api/', include(router.urls)),
    path('api/machine/<str:serial>/', views.api_machine_public, name='api-machine-public'),
]
