from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [

    # 🔥 APP ROUTES FIRST (VERY IMPORTANT)
    path('', include('users.urls')),

    # 🔥 DJANGO ADMIN
    path('admin/', admin.site.urls),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)





# from django.contrib import admin
# from django.urls import path, include
# from django.shortcuts import render
# from django.conf import settings
# from django.conf.urls.static import static

# # Home View
# def home(request):
#     return render(request, 'home.html')

# urlpatterns = [
#     path('admin/', admin.site.urls),
#     path('accounts/', include('django.contrib.auth.urls')),
#     path('', include('users.urls')),  # users routes moved
#     # path('', home, name='home'),  # Landing page
#     path('admin/', admin.site.urls),

# ]

# if settings.DEBUG:
#     urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
