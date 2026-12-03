from django.contrib import admin
from .models import SesionJWT


@admin.register(SesionJWT)
class SesionJWTAdmin(admin.ModelAdmin):

    list_display = (
        "usuario",
        "fecha_creacion",
        "fecha_expiracion",
        "activa"
    )

    list_filter = ("activa",)

    search_fields = ("usuario__username",)

    readonly_fields = (
        "id",
        "usuario",
        "session_key",
        "refresh_jti",
        "fecha_creacion",
        "fecha_expiracion",
        "activa",
        "fecha_revocacion"
    )

    actions = ["revocar_sesiones"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Revocar sesiones seleccionadas")
    def revocar_sesiones(self, request, queryset):

        for sesion in queryset.filter(activa=True):
            sesion.revocar()