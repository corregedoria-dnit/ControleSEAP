from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Verifica a disponibilidade HTTP sem exigir conectividade com o banco."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "seap-backend",
                "database": "not-checked",
            }
        )
