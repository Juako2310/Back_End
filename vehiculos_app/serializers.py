from datetime import date
from rest_framework import serializers
from .models import Vehiculo


class TextoVehiculoField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError('Debe ingresar texto.')
        return super().to_internal_value(data)


class VehiculoSerializer(serializers.ModelSerializer):
    marca = TextoVehiculoField(max_length=50)
    modelo = TextoVehiculoField(max_length=50)
    precio = serializers.IntegerField(min_value=500000, max_value=100000000)
    stock = serializers.IntegerField(min_value=0, max_value=2147483647)
    anio_fabricacion = serializers.IntegerField(min_value=1900)

    class Meta:
        model = Vehiculo
        fields = ['id', 'marca', 'modelo', 'precio', 'stock', 'anio_fabricacion']
        read_only_fields = ['id']

    def validate_anio_fabricacion(self, valor):
        if valor > date.today().year:
            raise serializers.ValidationError('El año no puede ser futuro.')
        return valor
