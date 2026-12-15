from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated


class AuthenticatedAdminDelete(IsAuthenticated):
    """Usuários autenticados operam; exclusões exigem perfil administrativo."""

    def has_object_permission(self, request, view, obj):
        if not super().has_object_permission(request, view, obj):
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return bool(request.user.is_staff or request.user.is_superuser)
        return True


class AdminOnlyWrite(IsAuthenticated):
    """Leitura para autenticados; cadastro e alteração de analistas somente por administradores."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_staff or request.user.is_superuser)
