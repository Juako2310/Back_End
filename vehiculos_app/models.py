from django.db import models

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import datetime

class Vehiculo(models.Model):
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    precio = models.IntegerField(validators=[MinValueValidator(1)])
    stock = models.IntegerField(validators=[MinValueValidator(0)])
    anio_fabricacion = models.IntegerField(
        validators=[MinValueValidator(1900), MaxValueValidator(datetime.date.today().year)],
        verbose_name="Año de fabricación"
    )

    def __str__(self):
        return f"{self.marca} {self.modelo}"