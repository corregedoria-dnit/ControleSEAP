from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AnalistaViewSet,
    DiligenciaViewSet,
    DistribuicaoViewSet,
    HealthView,
    CsrfTokenView,
    SessionLoginView,
    SessionLogoutView,
    CurrentUserView,
    ChangeInitialPasswordView,
    UsuarioViewSet,
    HistoricoStatusTACViewSet,
    NotaTecnicaViewSet,
    PessoaAcusadaViewSet,
    ProcessoAcusadoViewSet,
    ProcessoRelacionadoViewSet,
    ProcessoViewSet,
    ResultadoAcusadoViewSet,
    TACViewSet,
)

router = DefaultRouter()
router.register("processos", ProcessoViewSet, basename="processo")
router.register("acusados", PessoaAcusadaViewSet, basename="acusado")
router.register("processo-acusados", ProcessoAcusadoViewSet, basename="processo-acusado")
router.register("resultados-acusados", ResultadoAcusadoViewSet, basename="resultado-acusado")
router.register("analistas", AnalistaViewSet, basename="analista")
router.register("distribuicoes", DistribuicaoViewSet, basename="distribuicao")
router.register("notas-tecnicas", NotaTecnicaViewSet, basename="nota-tecnica")
router.register("diligencias", DiligenciaViewSet, basename="diligencia")
router.register("processos-relacionados", ProcessoRelacionadoViewSet, basename="processo-relacionado")
router.register("tacs", TACViewSet, basename="tac")
router.register("historico-status-tac", HistoricoStatusTACViewSet, basename="historico-status-tac")
router.register("usuarios", UsuarioViewSet, basename="usuario")

urlpatterns = [
    path("auth/csrf/", CsrfTokenView.as_view(), name="auth-csrf"),
    path("auth/login/", SessionLoginView.as_view(), name="auth-login"),
    path("auth/logout/", SessionLogoutView.as_view(), name="auth-logout"),
    path("auth/me/", CurrentUserView.as_view(), name="auth-me"),
    path("auth/change-password/", ChangeInitialPasswordView.as_view(), name="auth-change-password"),
    path("health/", HealthView.as_view(), name="health"),
    path("", include(router.urls)),
]
