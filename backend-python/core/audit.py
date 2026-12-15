import json

from django.core.serializers.json import DjangoJSONEncoder

from .models import RegistroAuditoria


def registrar_auditoria(*, usuario, entidade, objeto_id, acao, anteriores=None, novos=None):
    """Grava o evento em tabela independente dos registros operacionais."""
    RegistroAuditoria.objects.create(
        usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
        entidade=entidade,
        objeto_id=str(objeto_id),
        acao=acao,
        dados_anteriores=json.dumps(anteriores or {}, cls=DjangoJSONEncoder, ensure_ascii=False),
        dados_novos=json.dumps(novos or {}, cls=DjangoJSONEncoder, ensure_ascii=False),
    )
