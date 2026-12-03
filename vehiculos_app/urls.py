from django.urls import path
from . import views

urlpatterns = [

    path(
        "",
        views.login_pagina,
        name="login_pagina"
    ),

    path(
        "web/login/",
        views.login_web,
        name="login_web"
    ),

    path(
        "web/logout/",
        views.logout_pagina,
        name="logout_pagina"
    ),

    path("inicio/", views.inicio, name="inicio"),

    path("crear/", views.crear_vehiculo, name="crear_vehiculo"),

    path(
        "detalle/<int:id>/",
        views.detalle_vehiculo,
        name="detalle_vehiculo"
    ),

    path(
        "editar/<int:id>/",
        views.editar_vehiculo,
        name="editar_vehiculo"
    ),

    path(
        "eliminar/<int:id>/",
        views.eliminar_vehiculo,
        name="eliminar_vehiculo"
    ),

    path(
        "api/vehiculos/",
        views.VehiculosApiView.as_view(),
        name="api_vehiculos"
    ),

    path(
        "api/vehiculos/<int:id>/",
        views.VehiculoDetalleApiView.as_view(),
        name="api_vehiculo_detalle"
    ),

    path(
        "api/token/",
        views.LoginAPIView.as_view(),
        name="token_obtain_pair"
    ),

    path(
        "api/token/refresh/",
        views.RefreshAPIView.as_view(),
        name="token_refresh"
    ),

    path(
        "api/token/logout/",
        views.LogoutAPIView.as_view(),
        name="token_logout"
    ),
]