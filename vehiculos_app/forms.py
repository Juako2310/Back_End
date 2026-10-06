from django import forms
from .models import Vehiculo

# Formulario para CREAR
class VehiculoCrearForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = '__all__'

# Formulario para EDITAR
class VehiculoEditarForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = '__all__'
        widgets = {
            'anio_fabricacion': forms.NumberInput(attrs={'readonly': 'readonly'})
        }