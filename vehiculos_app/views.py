import json
from datetime import timedelta
from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed, ValidationError as DRFValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from .models import Vehiculo, SesionJWT


@transaction.atomic
def generar_tokens(usuario):

    refresh = RefreshToken.for_user(usuario)

    sesion = SesionJWT.objects.create(
        usuario=usuario,
        refresh_jti=refresh["jti"],
        fecha_expiracion=timezone.now() + timedelta(days=1)
    )

    refresh["sid"] = str(sesion.id)

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh)
    }, sesion


def validar_sesion(token):

    try:
        sesion = SesionJWT.objects.get(
            id=token["sid"],
            usuario_id=token["user_id"]
        )

    except (
        SesionJWT.DoesNotExist,
        ValidationError,
        KeyError,
        ValueError,
        TypeError
    ):
        raise AuthenticationFailed("Sesión inválida")

    if not sesion.es_valida():
        raise AuthenticationFailed("Sesión expirada o revocada")

    if not sesion.usuario.is_active:
        raise AuthenticationFailed("Usuario desactivado")

    return sesion


@transaction.atomic
def renovar_tokens(refresh_token):

    refresh = RefreshToken(refresh_token)

    sesion = validar_sesion(refresh)

    sesion = SesionJWT.objects.select_for_update().get(
        pk=sesion.pk
    )

    if not sesion.es_valida():
        raise AuthenticationFailed("Sesión expirada o revocada")

    if sesion.refresh_jti != refresh["jti"]:
        raise AuthenticationFailed("Refresh Token inválido")

    serializer = TokenRefreshSerializer(
        data={"refresh": refresh_token}
    )

    serializer.is_valid(raise_exception=True)

    tokens = serializer.validated_data

    if "refresh" in tokens:

        nuevo_refresh = RefreshToken(tokens["refresh"])

        sesion.refresh_jti = nuevo_refresh["jti"]

        sesion.save(update_fields=["refresh_jti"])

    return tokens



class JWTConSesionAuthentication(JWTAuthentication):

    def get_user(self, validated_token):

        usuario = super().get_user(validated_token)

        validar_sesion(validated_token)

        return usuario



def sesion_web_requerida(vista):

    @wraps(vista)
    def funcion(request, *args, **kwargs):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        if not access or not refresh:
            logout(request)
            return redirect("login_pagina")

        try:

            try:
                token = AccessToken(access)

            except TokenError:

                nuevos_tokens = renovar_tokens(refresh)

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

                token = AccessToken(request.session["access"])

            sesion = validar_sesion(token)

            if (
                not request.user.is_authenticated
                or request.user.id != sesion.usuario_id
                or sesion.session_key != request.session.session_key
            ):
                raise AuthenticationFailed("Sesión inválida")

        except (
            TokenError,
            AuthenticationFailed,
            InvalidToken,
            ValidationError,
            DRFValidationError
        ):

            logout(request)

            return redirect("login_pagina")

        return vista(request, *args, **kwargs)

    return funcion



class SessionJWTAuthentication(BaseAuthentication):

    def authenticate(self, request):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        if not access and not refresh:
            return None

        if not access or not refresh:
            logout(request)
            raise AuthenticationFailed("Sesión expirada")

        SessionAuthentication().enforce_csrf(request)

        try:

            try:
                token = AccessToken(access)

            except TokenError:

                nuevos_tokens = renovar_tokens(refresh)

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

                token = AccessToken(request.session["access"])

            sesion = validar_sesion(token)

            usuario_web = request._request.user

            if (
                not usuario_web.is_authenticated
                or usuario_web.id != sesion.usuario_id
                or sesion.session_key != request.session.session_key
            ):
                raise AuthenticationFailed("Sesión inválida")

            return sesion.usuario, token

        except (
            TokenError,
            AuthenticationFailed,
            InvalidToken,
            ValidationError,
            DRFValidationError
        ):

            logout(request)

            raise AuthenticationFailed(
                "Tu sesión ha expirado. Inicia sesión nuevamente."
            )


def login_pagina(request):

    return render(
        request,
        "vehiculos_app/login.html"
    )


@require_POST
def login_web(request):

    username = request.POST.get("username")
    password = request.POST.get("password")

    usuario = authenticate(
        request,
        username=username,
        password=password
    )

    if usuario is None:
        return render(
            request,
            "vehiculos_app/login.html",
            {"error": "Usuario o contraseña incorrectos"}
        )

    if request.user.is_authenticated:

        sesion_anterior = SesionJWT.objects.filter(
            usuario=request.user,
            session_key=request.session.session_key,
            activa=True
        ).first()

        if sesion_anterior:
            sesion_anterior.revocar()

    logout(request)
    login(request, usuario)

    tokens, sesion = generar_tokens(usuario)

    request.session["access"] = tokens["access"]
    request.session["refresh"] = tokens["refresh"]
    request.session["sid"] = str(sesion.id)

    sesion.fecha_expiracion = (
        timezone.now() + timedelta(minutes=30)
    )

    request.session.set_expiry(
        sesion.fecha_expiracion
    )

    request.session.save()
    sesion.session_key = request.session.session_key

    sesion.save(
        update_fields=[
            "session_key",
            "fecha_expiracion"
        ]
    )

    return redirect("inicio")

@require_POST
def logout_pagina(request):

    refresh = request.session.get("refresh")

    if request.user.is_authenticated:

        sesion = SesionJWT.objects.filter(
            usuario=request.user,
            session_key=request.session.session_key,
            activa=True
        ).first()

        if sesion:
            sesion.revocar()

    if refresh:

        try:
            RefreshToken(refresh).blacklist()

        except TokenError:
            pass

    logout(request)

    return redirect("login_pagina")


@sesion_web_requerida
def inicio(request):
    return render(request, "vehiculos_app/inicio.html")


@sesion_web_requerida
def crear_vehiculo(request):
    if request.method == 'POST':
        marca = request.POST.get('marca', '')
        modelo = request.POST.get('modelo', '')
        precio = request.POST.get('precio', 0)
        stock = request.POST.get('stock', 0)
        anio_fabricacion = request.POST.get('anio_fabricacion')

        if len(marca) > 50 or len(modelo) > 50:
            messages.error(request, 'La marca y el modelo no pueden superar los 50 caracteres.')
            return render(request, 'vehiculos_app/crear.html')

        if int(precio) < 500000 or int(stock) < 0:
            messages.error(request, 'El precio mínimo aceptado es de $500.000 y el stock no puede ser negativo.')
            return render(request, 'vehiculos_app/crear.html')
            
        if int(precio) > 100000000:
            messages.error(request, 'El precio excede el límite máximo permitido de $100.000.000.')
            return render(request, 'vehiculos_app/crear.html')

        Vehiculo.objects.create(
            marca=marca,
            modelo=modelo,
            precio=precio,
            stock=stock,
            anio_fabricacion=anio_fabricacion
        )
        messages.success(request, 'Vehículo creado correctamente.')
        return redirect('inicio')
        
    return render(request, 'vehiculos_app/crear.html')

@sesion_web_requerida
def detalle_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)
    return render(request, 'vehiculos_app/detalle.html', {'vehiculo': vehiculo})

@sesion_web_requerida
def editar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)

    if request.method == 'POST':
        marca = request.POST.get('marca', '')
        modelo = request.POST.get('modelo', '')
        precio = request.POST.get('precio', 0)
        stock = request.POST.get('stock', 0)
        anio_fabricacion = request.POST.get('anio_fabricacion')

        if len(marca) > 50 or len(modelo) > 50:
            messages.error(request, 'La marca y el modelo no pueden superar los 50 caracteres.')
            return render(request, 'vehiculos_app/editar.html', {'vehiculo': vehiculo})

        if int(precio) < 500000 or int(stock) < 0:
            messages.error(request, 'El precio mínimo aceptado es de $500.000 y el stock no puede ser negativo.')
            return render(request, 'vehiculos_app/editar.html', {'vehiculo': vehiculo})
            
        if int(precio) > 100000000:
            messages.error(request, 'El precio excede el límite máximo permitido de $100.000.000.')
            return render(request, 'vehiculos_app/editar.html', {'vehiculo': vehiculo})

        vehiculo.marca = marca
        vehiculo.modelo = modelo
        vehiculo.precio = precio
        vehiculo.stock = stock
        vehiculo.anio_fabricacion = anio_fabricacion
        vehiculo.save()
        
        messages.success(request, 'Vehículo actualizado correctamente.')
        return redirect('inicio')
    
    return render(request, 'vehiculos_app/editar.html', {'vehiculo': vehiculo})

@sesion_web_requerida
def eliminar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)

    if request.method == 'POST':
        vehiculo.delete()
        messages.success(request, 'Vehículo eliminado correctamente.')
        return redirect('inicio')
    
    return render(request, 'vehiculos_app/eliminar.html', {'vehiculo': vehiculo})


class LoginAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        username = request.data.get("username")
        password = request.data.get("password")

        if not isinstance(username, str) or not isinstance(password, str):
            return Response(
                {"error": "Credenciales inválidas"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not username or not password:
            return Response(
                {"error": "Todos los campos son obligatorios"},
                status=status.HTTP_400_BAD_REQUEST
            )

        usuario = authenticate(
            request,
            username=username,
            password=password
        )

        if usuario is None:

            return Response(
                {"error": "Usuario o contraseña incorrectos"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        tokens, sesion = generar_tokens(usuario)

        return Response({
            "mensaje": "Autenticación correcta",
            "usuario": usuario.username,
            "access": tokens["access"],
            "refresh": tokens["refresh"]
        }, status=status.HTTP_200_OK)



class RefreshAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        refresh = request.data.get("refresh")

        if not isinstance(refresh, str) or not refresh:

            return Response(
                {"error": "Refresh Token obligatorio"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            tokens = renovar_tokens(refresh)

            return Response(
                tokens,
                status=status.HTTP_200_OK
            )

        except (
            TokenError,
            InvalidToken,
            AuthenticationFailed,
            DRFValidationError
        ):

            return Response(
                {"error": "Token inválido, vencido o revocado"},
                status=status.HTTP_401_UNAUTHORIZED
            )


class LogoutAPIView(APIView):

    authentication_classes = [JWTConSesionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        sesion = validar_sesion(request.auth)

        sesion.revocar()

        from rest_framework_simplejwt.token_blacklist.models import (
            OutstandingToken,
            BlacklistedToken
        )

        token = OutstandingToken.objects.filter(
            jti=sesion.refresh_jti
        ).first()

        if token:
            BlacklistedToken.objects.get_or_create(
                token=token
            )

        return Response(
            {"mensaje": "Sesión cerrada correctamente"},
            status=status.HTTP_200_OK
        )



class VehiculosApiView(APIView):
    authentication_classes = [
        JWTConSesionAuthentication,
        SessionJWTAuthentication
    ]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        vehiculos = Vehiculo.objects.all()
        datos = []

        for v in vehiculos:
            datos.append({
                'id': v.id,
                'marca': v.marca,
                'modelo': v.modelo,
                'precio': v.precio,
                'stock': v.stock,
                'anio_fabricacion': v.anio_fabricacion
            })

        return Response(datos, status=status.HTTP_200_OK)

    def post(self, request):
        marca = request.data.get('marca', '')
        modelo = request.data.get('modelo', '')
        precio = request.data.get('precio')
        stock = request.data.get('stock')
        anio_fabricacion = request.data.get('anio_fabricacion')

        if not marca or not modelo or precio is None or stock is None or anio_fabricacion is None:
            return Response({'error': 'Todos los campos son obligatorios'}, status=status.HTTP_400_BAD_REQUEST)

        if len(marca) > 50 or len(modelo) > 50:
            return Response({'error': 'La marca y el modelo no pueden superar los 50 caracteres'}, status=status.HTTP_400_BAD_REQUEST)

        if int(precio) < 500000 or int(stock) < 0:
            return Response({'error': 'El precio mínimo aceptado es de $500.000 y el stock no puede ser negativo'}, status=status.HTTP_400_BAD_REQUEST)
            
        if int(precio) > 100000000:
            return Response({'error': 'El precio excede el límite máximo permitido de $100.000.000'}, status=status.HTTP_400_BAD_REQUEST)

        vehiculo = Vehiculo.objects.create(
            marca=marca,
            modelo=modelo,
            precio=precio,
            stock=stock,
            anio_fabricacion=anio_fabricacion
        )

        return Response({
            'mensaje': 'Vehículo creado correctamente',
            'vehiculo': {
                'id': vehiculo.id,
                'marca': vehiculo.marca,
                'modelo': vehiculo.modelo,
                'precio': vehiculo.precio,
                'stock': vehiculo.stock,
                'anio_fabricacion': vehiculo.anio_fabricacion
            }
        }, status=status.HTTP_201_CREATED)


class VehiculoDetalleApiView(APIView):
    authentication_classes = [
        JWTConSesionAuthentication,
        SessionJWTAuthentication
    ]
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        vehiculo = get_object_or_404(Vehiculo, id=id)
        return Response({
            'id': vehiculo.id,
            'marca': vehiculo.marca,
            'modelo': vehiculo.modelo,
            'precio': vehiculo.precio,
            'stock': vehiculo.stock,
            'anio_fabricacion': vehiculo.anio_fabricacion
        }, status=status.HTTP_200_OK)

    def put(self, request, id):
        vehiculo = get_object_or_404(Vehiculo, id=id)

        marca = request.data.get('marca', vehiculo.marca)
        modelo = request.data.get('modelo', vehiculo.modelo)
        precio = request.data.get('precio', vehiculo.precio)
        stock = request.data.get('stock', vehiculo.stock)
        anio_fabricacion = request.data.get('anio_fabricacion', vehiculo.anio_fabricacion)

        if len(marca) > 50 or len(modelo) > 50:
            return Response({'error': 'La marca y el modelo no pueden superar los 50 caracteres'}, status=status.HTTP_400_BAD_REQUEST)

        if int(precio) < 500000 or int(stock) < 0:
            return Response({'error': 'El precio mínimo aceptado es de $500.000 y el stock no puede ser negativo'}, status=status.HTTP_400_BAD_REQUEST)
            
        if int(precio) > 100000000:
            return Response({'error': 'El precio excede el límite máximo permitido de $100.000.000'}, status=status.HTTP_400_BAD_REQUEST)

        vehiculo.marca = marca
        vehiculo.modelo = modelo
        vehiculo.precio = precio
        vehiculo.stock = stock
        vehiculo.anio_fabricacion = anio_fabricacion
        vehiculo.save()

        return Response({
            'mensaje': 'Vehículo actualizado correctamente',
            'vehiculo': {
                'id': vehiculo.id,
                'marca': vehiculo.marca,
                'modelo': vehiculo.modelo,
                'precio': vehiculo.precio,
                'stock': vehiculo.stock,
                'anio_fabricacion': vehiculo.anio_fabricacion
            }
        }, status=status.HTTP_200_OK)

    def delete(self, request, id):
        vehiculo = get_object_or_404(Vehiculo, id=id)
        vehiculo.delete()
        return Response({'mensaje': 'Vehículo eliminado correctamente'}, status=status.HTTP_204_NO_CONTENT)
