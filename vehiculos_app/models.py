from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime
import uuid


class Vehiculo(models.Model):
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    precio = models.IntegerField(
        validators=[MinValueValidator(1)]
    )
    stock = models.IntegerField(
        validators=[MinValueValidator(0)]
    )
    anio_fabricacion = models.IntegerField(
        validators=[
            MinValueValidator(1900),
            MaxValueValidator(datetime.date.today().year)
        ],
        verbose_name="Año de fabricación"
    )

    def __str__(self):
        return f"{self.marca} {self.modelo}"


class SesionJWT(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    session_key = models.CharField(
        max_length=40,
        blank=True,
        null=True
    )

    refresh_jti = models.CharField(
        max_length=255,
        unique=True
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    fecha_expiracion = models.DateTimeField()

    activa = models.BooleanField(default=True)

    fecha_revocacion = models.DateTimeField(
        null=True,
        blank=True
    )

    def es_valida(self):
        return (
            self.activa
            and self.fecha_expiracion > timezone.now()
        )

    def revocar(self):
        self.activa = False
        self.fecha_revocacion = timezone.now()
        self.save(
            update_fields=["activa", "fecha_revocacion"]
        )

    def __str__(self):
        return f"Sesion de {self.usuario.username}"