import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import TokenAuthentication

from .models import Vehiculo


# VISTAS WEB (SESIONES + HTML)

def login_pagina(request):
    if request.user.is_authenticated:
        return redirect('inicio')
        
    if request.method == 'POST':
        username_req = request.POST.get('username')
        password_req = request.POST.get('password')
        
        usuario = authenticate(request, username=username_req, password=password_req)
        
        if usuario is not None:
            login(request, usuario)
            return redirect('inicio')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
            
    return render(request, 'vehiculos_app/login.html')

def logout_pagina(request):
    logout(request)
    return redirect('login_pagina')

@login_required
def inicio(request):
    vehiculos = Vehiculo.objects.all()
    return render(request, 'vehiculos_app/inicio.html', {'vehiculos': vehiculos})

@login_required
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

@login_required
def detalle_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)
    return render(request, 'vehiculos_app/detalle.html', {'vehiculo': vehiculo})

@login_required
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

@login_required
def eliminar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)

    if request.method == 'POST':
        vehiculo.delete()
        messages.success(request, 'Vehículo eliminado correctamente.')
        return redirect('inicio')
    
    return render(request, 'vehiculos_app/eliminar.html', {'vehiculo': vehiculo})



# API REST (JSON + TOKENS)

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