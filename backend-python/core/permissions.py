from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated


class SeapAuthenticated(IsAuthenticated):
    """Exige autenticação e troca da senha provisória antes do uso do sistema."""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        try:
            profile = request.user.perfil_seap
        except ObjectDoesNotExist:
            profile = None
        must_change = profile.deve_trocar_senha if profile else True
        if must_change and not getattr(view, "allow_during_password_change", False):
            return False
        return True


class AuthenticatedAdminDelete(SeapAuthenticated):
    """Usuários autenticados operam; exclusões exigem perfil administrativo."""
    def has_object_permission(self, request, view, obj):
        if not super().has_object_permission(request, view, obj):
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return bool(request.user.is_staff or request.user.is_superuser)
        return True


class AdminOnlyWrite(SeapAuthenticated):
    """Leitura para autenticados; escrita de analistas somente por administradores."""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_staff or request.user.is_superuser)


class AdminOnly(SeapAuthenticated):
    """Todas as operações de administração de usuários exigem perfil administrativo."""
    def has_permission(self, request, view):
        return bool(
            super().has_permission(request, view)
            and (request.user.is_staff or request.user.is_superuser)
        )
