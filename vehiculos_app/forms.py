from datetime import date
from django import forms
from .models import Vehiculo


class VehiculoCrearForm(forms.ModelForm):
    precio = forms.IntegerField(min_value=500000, max_value=100000000)
    stock = forms.IntegerField(min_value=0, max_value=2147483647)

    class Meta:
        model = Vehiculo
        fields = ['marca', 'modelo', 'precio', 'stock', 'anio_fabricacion']

    def clean_anio_fabricacion(self):
        anio = self.cleaned_data['anio_fabricacion']
        if not 1900 <= anio <= date.today().year:
            raise forms.ValidationError('El año debe estar entre 1900 y el año actual.')
        return anio


class VehiculoEditarForm(VehiculoCrearForm):
    pass
