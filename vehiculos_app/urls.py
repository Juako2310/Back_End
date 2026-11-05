from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_pagina, name='login_pagina'),

    path('vehiculos/', views.inicio, name='inicio'),

    path('crear/', views.crear_vehiculo, name='crear_vehiculo'),
    path('detalle/<int:id>/', views.detalle_vehiculo, name='detalle_vehiculo'),
    path('editar/<int:id>/', views.editar_vehiculo, name='editar_vehiculo'),
    path('eliminar/<int:id>/', views.eliminar_vehiculo, name='eliminar_vehiculo'),

    path('api/login/', views.LoginAPIView.as_view(), name='login_api'),

    path('api/vehiculos/', views.VehiculosApiView.as_view(), name='api_vehiculos'),

    path('api/vehiculos/<int:id>/', views.VehiculoDetalleApiView.as_view(), name='api_vehiculo_detalle'),
    path('logout/', views.logout_pagina, name='logout_pagina'),
]