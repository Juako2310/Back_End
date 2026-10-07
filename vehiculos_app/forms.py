from django import forms
from .models import Vehiculo

class VehiculoCrearForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = '__all__'

class VehiculoEditarForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = '__all__'