import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth import authenticate

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import TokenAuthentication

from .models import Vehiculo


def inicio(request):
    vehiculos = Vehiculo.objects.all()
    return render(request, 'vehiculos_app/inicio.html', {'vehiculos': vehiculos})

def crear_vehiculo(request):
    if request.method == 'POST':
        marca = request.POST['marca']
        modelo = request.POST['modelo']
        precio = request.POST['precio']
        stock = request.POST['stock']
        anio_fabricacion = request.POST['anio_fabricacion']

        Vehiculo.objects.create(
            marca=marca,
            modelo=modelo,
            precio=precio,
            stock=stock,
            anio_fabricacion=anio_fabricacion
        )
        return redirect('inicio')
    return render(request, 'vehiculos_app/crear.html')

def detalle_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)
    return render(request, 'vehiculos_app/detalle.html', {'vehiculo': vehiculo})

def editar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)

    if request.method == 'POST':
        vehiculo.marca = request.POST['marca']
        vehiculo.modelo = request.POST['modelo']
        vehiculo.precio = request.POST['precio']
        vehiculo.stock = request.POST['stock']
        vehiculo.anio_fabricacion = request.POST['anio_fabricacion']
        vehiculo.save()
        return redirect('inicio')
    
    return render(request, 'vehiculos_app/editar.html', {'vehiculo': vehiculo})

def eliminar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)

    if request.method == 'POST':
        vehiculo.delete()
        return redirect('inicio')
    
    return render(request, 'vehiculos_app/eliminar.html', {'vehiculo': vehiculo})

def login_pagina(request):
    return render(request, 'vehiculos_app/login.html')


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')

        usuario = authenticate(username=username, password=password)

        if usuario is not None:
            token, creado = Token.objects.get_or_create(user=usuario)
            return Response({
                'mensaje': 'Autenticación correcta',
                'usuario': usuario.username,
                'token': token.key
            }, status=status.HTTP_200_OK)

        return Response({
            'error': 'Usuario o contraseña incorrecta'
        }, status=status.HTTP_401_UNAUTHORIZED)


class VehiculosApiView(APIView):
    authentication_classes = [TokenAuthentication]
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
        marca = request.data.get('marca')
        modelo = request.data.get('modelo')
        precio = request.data.get('precio')
        stock = request.data.get('stock')
        anio_fabricacion = request.data.get('anio_fabricacion')

        if not marca or not modelo or precio is None or stock is None or anio_fabricacion is None:
            return Response({
                'error': 'Todos los campos son obligatorios'
            }, status=status.HTTP_400_BAD_REQUEST)

        if int(precio) < 1 or int(stock) < 0:
            return Response({
                'error': 'El precio debe ser mayor a 0 y el stock no puede ser negativo'
            }, status=status.HTTP_400_BAD_REQUEST)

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
    authentication_classes = [TokenAuthentication]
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

        if int(precio) < 1 or int(stock) < 0:
            return Response({
                'error': 'El precio debe ser mayor a 0 y el stock no puede ser negativo'
            }, status=status.HTTP_400_BAD_REQUEST)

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