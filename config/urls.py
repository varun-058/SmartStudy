from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Built-in Technical Admin
    path('django-admin/', admin.site.urls),
    
    # Strictly Permitted 3 Apps
    path('admin-portal/', include('admin_app.urls', namespace='admin_app')),
    path('instructor/', include('instructor_app.urls', namespace='instructor_app')),
    path('', include('learner_app.urls', namespace='learner')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
