from django.db import transaction
from django.forms.models import model_to_dict
from django.utils import timezone
from rest_framework import filters, mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .audit import registrar_auditoria
from .models import (
    Analista,
    Diligencia,
    Distribuicao,
    HistoricoStatusTAC,
    NotaTecnica,
    PessoaAcusada,
    ProcessoAcusado,
    ProcessoAdmissibilidade,
    ProcessoRelacionado,
    ResultadoAcusado,
    TAC,
)
from .permissions import AdminOnlyWrite, AuthenticatedAdminDelete
from .serializers import (
    AnalistaSerializer,
    HistoricoStatusTACSerializer,
    DiligenciaSerializer,
    DistribuicaoSerializer,
    NotaTecnicaSerializer,
    PessoaAcusadaSerializer,
    ProcessoAcusadoSerializer,
    ProcessoAdmissibilidadeSerializer,
    ProcessoRelacionadoSerializer,
    ResultadoAcusadoSerializer,
    TACSerializer,
)


class AuditedModelViewSet(viewsets.ModelViewSet):
    audit_entity = "registro"

    def perform_create(self, serializer):
        with transaction.atomic():
            instance = serializer.save()
            registrar_auditoria(
                usuario=self.request.user,
                entidade=self.audit_entity,
                objeto_id=instance.pk,
                acao="criacao",
                novos=model_to_dict(instance),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            instance = self.get_object()
            anteriores = model_to_dict(instance)
            save_kwargs = {"updated_at": timezone.now()} if hasattr(instance, "updated_at") else {}
            instance = serializer.save(**save_kwargs)
            registrar_auditoria(
                usuario=self.request.user,
                entidade=self.audit_entity,
                objeto_id=instance.pk,
                acao="alteracao",
                anteriores=anteriores,
                novos=model_to_dict(instance),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            registrar_auditoria(
                usuario=self.request.user,
                entidade=self.audit_entity,
                objeto_id=instance.pk,
                acao="exclusao",
                anteriores=model_to_dict(instance),
            )
            instance.delete()


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "status": "ok",
            "service": "seap-backend",
            "database": "not-checked",
        })



class HistoricoStatusTACViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistoricoStatusTAC.objects.select_related("tac", "usuario")
    serializer_class = HistoricoStatusTACSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get("tac_id"):
            queryset = queryset.filter(tac_id_original=params["tac_id"])
        if params.get("usuario_id"):
            queryset = queryset.filter(usuario_id=params["usuario_id"])
        if params.get("data_inicio"):
            queryset = queryset.filter(data_alteracao__date__gte=params["data_inicio"])
        if params.get("data_fim"):
            queryset = queryset.filter(data_alteracao__date__lte=params["data_fim"])
        return queryset

class ProcessoViewSet(viewsets.ModelViewSet):
    queryset = ProcessoAdmissibilidade.objects.all()
    serializer_class = ProcessoAdmissibilidadeSerializer
    permission_classes = [AuthenticatedAdminDelete]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["sei", "data_entrada", "data_conhecimento", "status"]
    ordering = ["sei"]

    def get_queryset(self):
        queryset = super().get_queryset().prefetch_related("vinculos_acusados__acusado")
        params = self.request.query_params
        if params.get("sei"):
            queryset = queryset.filter(sei__icontains=params["sei"])
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("data_entrada_inicio"):
            queryset = queryset.filter(data_entrada__gte=params["data_entrada_inicio"])
        if params.get("data_entrada_fim"):
            queryset = queryset.filter(data_entrada__lte=params["data_entrada_fim"])
        return queryset

    def _dependent_snapshot(self, instance):
        return {
            "processo": model_to_dict(instance),
            "acusados_vinculados": [
                model_to_dict(item) for item in instance.vinculos_acusados.select_related("acusado")
            ],
            "distribuicoes": [model_to_dict(item) for item in instance.distribuicoes.all()],
            "notas_tecnicas": (
                model_to_dict(instance.nota_tecnica) if hasattr(instance, "nota_tecnica") else None
            ),
            "diligencias": [model_to_dict(item) for item in instance.diligencias.all()],
            "tacs": [model_to_dict(item) for item in instance.tacs.all()],
            "historico_status_tac": [
                model_to_dict(item)
                for item in HistoricoStatusTAC.objects.filter(tac__processo_origem=instance)
            ],
            "resultados_acusados": [
                model_to_dict(item)
                for item in ResultadoAcusado.objects.filter(processo_acusado__processo=instance)
            ],
            "processos_relacionados_origem": [
                model_to_dict(item) for item in instance.relacoes_origem.all()
            ],
            "processos_relacionados_destino": [
                model_to_dict(item) for item in instance.relacoes_destino.all()
            ],
        }

    def perform_create(self, serializer):
        with transaction.atomic():
            instance = serializer.save()
            registrar_auditoria(
                usuario=self.request.user,
                entidade="processo",
                objeto_id=instance.pk,
                acao="criacao",
                novos=self._dependent_snapshot(instance),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            instance = self.get_object()
            anteriores = self._dependent_snapshot(instance)
            instance = serializer.save(updated_at=timezone.now())
            if instance.status == ProcessoAdmissibilidade.Status.CONCLUIDO:
                active = Distribuicao.objects.select_for_update().filter(
                    processo=instance, encerrada_em__isnull=True
                )
                for distribution in active:
                    before = model_to_dict(distribution)
                    distribution.encerrada_em = timezone.now()
                    distribution.save(update_fields=["encerrada_em"])
                    registrar_auditoria(
                        usuario=self.request.user,
                        entidade="distribuicao",
                        objeto_id=distribution.pk,
                        acao="alteracao",
                        anteriores=before,
                        novos=model_to_dict(distribution),
                    )
            registrar_auditoria(
                usuario=self.request.user,
                entidade="processo",
                objeto_id=instance.pk,
                acao="alteracao",
                anteriores=anteriores,
                novos=self._dependent_snapshot(instance),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            before = self._dependent_snapshot(instance)
            registrar_auditoria(
                usuario=self.request.user,
                entidade="processo",
                objeto_id=instance.pk,
                acao="exclusao",
                anteriores=before,
            )
            instance.delete()


class TACViewSet(viewsets.ModelViewSet):
    queryset = TAC.objects.select_related(
        "processo_origem", "processo_acusado__acusado"
    ).prefetch_related("historico_status")
    serializer_class = TACSerializer
    permission_classes = [AuthenticatedAdminDelete]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["numero_processo", "status", "data_proposta", "data_publicacao", "data_limite"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get("processo_origem_id"):
            queryset = queryset.filter(processo_origem_id=params["processo_origem_id"])
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("data_publicacao_inicio"):
            queryset = queryset.filter(data_publicacao__gte=params["data_publicacao_inicio"])
        if params.get("data_publicacao_fim"):
            queryset = queryset.filter(data_publicacao__lte=params["data_publicacao_fim"])
        return queryset

    def perform_create(self, serializer):
        with transaction.atomic():
            process = serializer.validated_data["processo_origem"]
            ProcessoAdmissibilidade.objects.select_for_update().get(pk=process.pk)
            accused_link = serializer.validated_data.get("processo_acusado")
            if serializer.validated_data.get("status") == TAC.Status.CELEBRADO and accused_link:
                if TAC.objects.filter(
                    processo_origem=process,
                    processo_acusado=accused_link,
                    status=TAC.Status.CELEBRADO,
                ).exists():
                    raise ValidationError(
                        {"status": "Esse acusado já possui um TAC celebrado neste processo."}
                    )
            tac = serializer.save()
            HistoricoStatusTAC.objects.create(
                tac=tac,
                tac_id_original=tac.pk,
                status_anterior="",
                status_novo=tac.status,
                usuario=self.request.user,
                observacao="Registro inicial do TAC.",
            )
            registrar_auditoria(
                usuario=self.request.user,
                entidade="tac",
                objeto_id=tac.pk,
                acao="criacao",
                novos=model_to_dict(tac),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            instance = self.get_object()
            ProcessoAdmissibilidade.objects.select_for_update().get(
                pk=instance.processo_origem_id
            )
            anteriores = model_to_dict(instance)
            status_anterior = instance.status
            process = serializer.validated_data.get("processo_origem", instance.processo_origem)
            accused_link = serializer.validated_data.get(
                "processo_acusado", instance.processo_acusado
            )
            status_novo = serializer.validated_data.get("status", instance.status)
            if status_novo == TAC.Status.CELEBRADO and accused_link:
                duplicate = TAC.objects.filter(
                    processo_origem=process,
                    processo_acusado=accused_link,
                    status=TAC.Status.CELEBRADO,
                ).exclude(pk=instance.pk)
                if duplicate.exists():
                    raise ValidationError(
                        {"status": "Esse acusado já possui um TAC celebrado neste processo."}
                    )
            tac = serializer.save()
            if status_anterior != tac.status:
                HistoricoStatusTAC.objects.create(
                    tac=tac,
                    tac_id_original=tac.pk,
                    status_anterior=status_anterior,
                    status_novo=tac.status,
                    usuario=self.request.user,
                    observacao=self.request.data.get("observacao_status", ""),
                )
            registrar_auditoria(
                usuario=self.request.user,
                entidade="tac",
                objeto_id=tac.pk,
                acao="alteracao",
                anteriores=anteriores,
                novos=model_to_dict(tac),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            registrar_auditoria(
                usuario=self.request.user,
                entidade="tac",
                objeto_id=instance.pk,
                acao="exclusao",
                anteriores=model_to_dict(instance),
            )
            instance.delete()


class PessoaAcusadaViewSet(AuditedModelViewSet):
    audit_entity = "acusado"
    queryset = PessoaAcusada.objects.all()
    serializer_class = PessoaAcusadaSerializer
    permission_classes = [AuthenticatedAdminDelete]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["nome", "tipo"]
    ordering = ["nome"]


class ProcessoAcusadoViewSet(AuditedModelViewSet):
    audit_entity = "processo_acusado"
    queryset = ProcessoAcusado.objects.select_related("processo", "acusado")
    serializer_class = ProcessoAcusadoSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        process_id = self.request.query_params.get("processo_id")
        if process_id:
            queryset = queryset.filter(processo_id=process_id)
        return queryset

    def perform_destroy(self, instance):
        snapshot = model_to_dict(instance)
        snapshot["resultado_individual"] = (
            model_to_dict(instance.resultado_individual)
            if hasattr(instance, "resultado_individual")
            else None
        )
        snapshot["tacs"] = [model_to_dict(item) for item in instance.tacs.all()]
        snapshot["historico_status_tac"] = [
            model_to_dict(item)
            for item in HistoricoStatusTAC.objects.filter(tac__processo_acusado=instance)
        ]
        with transaction.atomic():
            registrar_auditoria(
                usuario=self.request.user,
                entidade=self.audit_entity,
                objeto_id=instance.pk,
                acao="exclusao",
                anteriores=snapshot,
            )
            instance.delete()


class ResultadoAcusadoViewSet(AuditedModelViewSet):
    audit_entity = "resultado_acusado"
    queryset = ResultadoAcusado.objects.select_related(
        "processo_acusado__processo", "processo_acusado__acusado"
    )
    serializer_class = ResultadoAcusadoSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        process_id = self.request.query_params.get("processo_id")
        if process_id:
            queryset = queryset.filter(processo_acusado__processo_id=process_id)
        accused_id = self.request.query_params.get("acusado_id")
        if accused_id:
            queryset = queryset.filter(processo_acusado__acusado_id=accused_id)
        return queryset


class AnalistaViewSet(AuditedModelViewSet):
    audit_entity = "analista"
    queryset = Analista.objects.all()
    serializer_class = AnalistaSerializer
    permission_classes = [AdminOnlyWrite]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["nome", "tipo", "ativo"]
    ordering = ["nome"]


class DistribuicaoViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Distribuicao.objects.select_related("processo", "analista", "usuario_distribuidor")
    serializer_class = DistribuicaoSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        process_id = self.request.query_params.get("processo_id")
        if process_id:
            queryset = queryset.filter(processo_id=process_id)
        analyst_id = self.request.query_params.get("analista_id")
        if analyst_id:
            queryset = queryset.filter(analista_id=analyst_id)
        return queryset

    def perform_create(self, serializer):
        with transaction.atomic():
            process = serializer.validated_data["processo"]
            ProcessoAdmissibilidade.objects.select_for_update().get(pk=process.pk)
            if Distribuicao.objects.filter(
                processo=process, encerrada_em__isnull=True
            ).exists():
                raise ValidationError({"processo": "O processo já possui distribuição ativa."})
            distribution = serializer.save()
            process.status = ProcessoAdmissibilidade.Status.EM_ANALISE
            process.ips = distribution.ips
            process.updated_at = timezone.now()
            process.save(update_fields=["status", "ips", "updated_at"])
            registrar_auditoria(
                usuario=self.request.user,
                entidade="distribuicao",
                objeto_id=distribution.pk,
                acao="criacao",
                novos=model_to_dict(distribution),
            )


class NotaTecnicaViewSet(AuditedModelViewSet):
    audit_entity = "nota_tecnica"
    queryset = NotaTecnica.objects.select_related("processo")
    serializer_class = NotaTecnicaSerializer
    permission_classes = [AuthenticatedAdminDelete]


class DiligenciaViewSet(AuditedModelViewSet):
    audit_entity = "diligencia"
    queryset = Diligencia.objects.select_related("processo")
    serializer_class = DiligenciaSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        process_id = self.request.query_params.get("processo_id")
        if process_id:
            queryset = queryset.filter(processo_id=process_id)
        return queryset


class ProcessoRelacionadoViewSet(AuditedModelViewSet):
    audit_entity = "processo_relacionado"
    queryset = ProcessoRelacionado.objects.select_related("processo", "processo_relacionado")
    serializer_class = ProcessoRelacionadoSerializer
    permission_classes = [AuthenticatedAdminDelete]

    def get_queryset(self):
        queryset = super().get_queryset()
        process_id = self.request.query_params.get("processo_id")
        if process_id:
            queryset = queryset.filter(processo_id=process_id)
        return queryset
