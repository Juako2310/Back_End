from django.shortcuts import render, redirect, get_object_or_404
from .models import Vehiculo
from .forms import VehiculoCrearForm, VehiculoEditarForm

# Leer (Consultar)
def lista_vehiculos(request):
    vehiculos = Vehiculo.objects.all()
    return render(request, 'vehiculos_app/lista.html', {'vehiculos': vehiculos})

# Crear
def crear_vehiculo(request):
    if request.method == 'POST':
        form = VehiculoCrearForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('lista_vehiculos')
    else:
        form = VehiculoCrearForm()
    return render(request, 'vehiculos_app/crear.html', {'form': form})

# Modificar
def editar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)
    if request.method == 'POST':
        form = VehiculoEditarForm(request.POST, instance=vehiculo)
        if form.is_valid():
            form.save()
            return redirect('lista_vehiculos')
    else:
        form = VehiculoEditarForm(instance=vehiculo)
    return render(request, 'vehiculos_app/editar.html', {'form': form})

# Eliminar
def eliminar_vehiculo(request, id):
    vehiculo = get_object_or_404(Vehiculo, id=id)
    if request.method == 'POST':
        vehiculo.delete()
        return redirect('lista_vehiculos')
    return render(request, 'vehiculos_app/eliminar.html', {'vehiculo': vehiculo})