from __future__ import annotations

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def gerar_id_texto() -> str:
    """Gera identificador textual compatível com a chave legada de processos."""
    return str(uuid.uuid4())


TAC_ACUSADO_PENDENTE = (
    "Acusado será definido manualmente após a migração da base de dados"
)


class ProcessoAdmissibilidade(models.Model):
    class Status(models.TextChoices):
        CADASTRADO = "cadastrado", "Cadastrado"
        AGUARDANDO_DISTRIBUICAO = "aguardando_distribuicao", "Aguardando distribuição"
        EM_ANALISE = "em_analise", "Em análise"
        PENDENTE_CORREGEDOR = (
            "pendente_analise_corregedor",
            "Pendente de análise do(a) corregedor(a)",
        )
        SUSPENSO = "suspenso", "Suspenso"
        CONCLUIDO = "concluido", "Concluído"

    class ResultadoPreliminar(models.TextChoices):
        ARQUIVADO = (
            "arquivado_apos_analise_preliminar",
            "Arquivado após análise preliminar",
        )
        ENCAMINHADO = (
            "encaminhado_ao_juizo_admissibilidade",
            "Encaminhado ao juízo de admissibilidade",
        )
        JUNTADO = (
            "juntado_a_processo_existente",
            "Juntado a processo existente",
        )

    id = models.CharField(max_length=80, primary_key=True, default=gerar_id_texto, editable=False)
    sei = models.CharField(max_length=80, db_index=True)
    data_entrada = models.DateField(null=True, blank=True, db_column="data_ent")
    objeto = models.TextField(blank=True, default="")
    unidade_origem = models.TextField(blank=True, default="")
    documento_origem = models.TextField(blank=True, default="", db_column="doc_origem")
    municipio_ibge = models.CharField(max_length=7, blank=True, default="")
    uf = models.CharField(max_length=2, blank=True, default="")
    localidade_detalhes = models.TextField(blank=True, default="")

    # Campos de origem mantidos para preservar conteúdo e permitir migração auditável.
    juntado = models.CharField(max_length=80, null=True, blank=True)
    relacionados_legado = models.TextField(blank=True, default="", db_column="relacionados")
    op_policial = models.BooleanField(null=True, blank=True)
    op_policial_detalhes = models.TextField(null=True, blank=True)
    possui_inquerito = models.BooleanField(null=True, blank=True)
    inquerito_detalhes = models.TextField(null=True, blank=True)
    cadastrado_epad = models.BooleanField(null=True, blank=True, db_column="cad_epad")
    epad_detalhes = models.TextField(null=True, blank=True)
    prioritario = models.BooleanField(null=True, blank=True)
    tipo_acusado_legado = models.CharField(max_length=30, blank=True, default="", db_column="tipo_acusado")
    penalidades_legado = models.TextField(blank=True, default="", db_column="penalidades")
    data_conhecimento = models.DateField(null=True, blank=True)
    calc_advertencia_legado = models.TextField(blank=True, default="", db_column="calc_advertencia")
    calc_suspensao_legado = models.TextField(blank=True, default="", db_column="calc_suspensao")
    calc_demissao_legado = models.TextField(blank=True, default="", db_column="calc_demissao")
    calc_pj_legado = models.TextField(blank=True, default="", db_column="calc_pj")
    analista_legado = models.TextField(blank=True, default="", db_column="analista")
    data_distribuicao_legado = models.DateField(null=True, blank=True, db_column="data_distribuicao")
    prazo_nt_data_legado = models.DateField(null=True, blank=True, db_column="prazo_nt_data")
    data_entrega_nt_legado = models.DateField(null=True, blank=True, db_column="data_entrega_nt")
    status_manual_legado = models.CharField(max_length=100, blank=True, default="", db_column="status_manual")
    data_despacho = models.DateField(null=True, blank=True)
    acusados_legado = models.TextField(blank=True, default="", db_column="acusados")
    resultado_legado = models.TextField(blank=True, default="", db_column="resultado")
    doc_resp_legado = models.TextField(blank=True, default="", db_column="doc_resp")
    tac_apto_legado = models.BooleanField(null=True, blank=True, db_column="tac_apto")
    tac_sit_legado = models.TextField(blank=True, default="", db_column="tac_sit")
    tac_obs_legado = models.TextField(blank=True, default="", db_column="tac_obs")
    obs = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    ips = models.BooleanField(default=False)
    resultados_acusados_legado = models.TextField(
        blank=True, default="", db_column="resultados_acusados"
    )
    data_analise_preliminar = models.DateField(null=True, blank=True)
    tac_status_data_legado = models.DateField(null=True, blank=True, db_column="tac_status_data")
    tac_data_limite_legado = models.DateField(null=True, blank=True, db_column="tac_data_limite")
    tac_numero_processo_legado = models.CharField(
        max_length=80, blank=True, default="", db_column="tac_numero_processo"
    )
    diligencias_legado = models.TextField(blank=True, default="", db_column="diligencias")
    tipos_processos_relacionados_legado = models.TextField(
        blank=True, default="", db_column="tipos_processos_relacionados"
    )

    # Campos operacionais novos, sem reutilizar ou apagar os campos legados.
    status = models.CharField(
        max_length=40, choices=Status.choices, default=Status.CADASTRADO, db_index=True
    )
    resultado_preliminar = models.CharField(
        max_length=60, choices=ResultadoPreliminar.choices, blank=True, default=""
    )

    class Meta:
        db_table = "processos"
        ordering = ("sei",)
        indexes = [
            models.Index(fields=("status", "data_entrada"), name="ix_proc_status_entrada"),
            models.Index(fields=("data_conhecimento",), name="ix_proc_conhecimento"),
        ]

    def __str__(self) -> str:
        return self.sei

    def clean(self):
        super().clean()
        if self.resultado_preliminar == self.ResultadoPreliminar.JUNTADO and not self.juntado:
            raise ValidationError({"juntado": "Informe o SEI do processo ao qual houve juntada."})
        if self.resultado_preliminar and self.resultado_preliminar != self.ResultadoPreliminar.JUNTADO and self.juntado:
            raise ValidationError({"juntado": "O campo juntado deve ficar vazio para esse resultado preliminar."})


class PessoaAcusada(models.Model):
    class Tipo(models.TextChoices):
        PF = "PF", "Pessoa física"
        PJ = "PJ", "Pessoa jurídica"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=300)
    tipo = models.CharField(max_length=2, choices=Tipo.choices)
    documento = models.CharField(max_length=20, blank=True, default="", db_index=True)
    identificacao_legada = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "acusados"
        ordering = ("nome",)

    def __str__(self) -> str:
        return self.nome


class ProcessoAcusado(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="vinculos_acusados"
    )
    acusado = models.ForeignKey(
        PessoaAcusada, on_delete=models.PROTECT, related_name="vinculos_processos"
    )
    nome_legado = models.CharField(max_length=300, blank=True, default="")
    tipo_legado = models.CharField(max_length=30, blank=True, default="")
    dados_legados = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "processos_acusados"
        constraints = [
            models.UniqueConstraint(
                fields=("processo", "acusado"), name="uq_processo_acusado"
            )
        ]
        ordering = ("processo_id", "acusado__nome")

    def __str__(self) -> str:
        return f"{self.processo.sei} — {self.acusado.nome}"


class ResultadoAcusado(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo_acusado = models.OneToOneField(
        ProcessoAcusado, on_delete=models.CASCADE, related_name="resultado_individual"
    )
    categoria = models.CharField(max_length=120)
    observacoes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "resultados_acusados"
        ordering = ("categoria",)

    def __str__(self) -> str:
        return f"{self.processo_acusado.acusado.nome}: {self.categoria}"


class Analista(models.Model):
    class Tipo(models.TextChoices):
        SERVIDOR = "servidor", "Servidor"
        COLABORADOR = "colaborador", "Colaborador"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=200)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    ativo = models.BooleanField(default=True)
    afastamento_inicio = models.DateField(null=True, blank=True)
    afastamento_fim = models.DateField(null=True, blank=True)
    observacoes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "analistas"
        ordering = ("nome",)

    def __str__(self) -> str:
        return self.nome

    @property
    def em_afastamento(self) -> bool:
        hoje = timezone.localdate()
        return bool(
            self.afastamento_inicio
            and self.afastamento_fim
            and self.afastamento_inicio <= hoje <= self.afastamento_fim
        )


class Distribuicao(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="distribuicoes"
    )
    analista = models.ForeignKey(
        Analista, on_delete=models.PROTECT, related_name="distribuicoes"
    )
    data_distribuicao = models.DateTimeField(default=timezone.now)
    encerrada_em = models.DateTimeField(null=True, blank=True, db_index=True)
    ips = models.BooleanField(default=False)
    usuario_distribuidor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="distribuicoes_realizadas",
    )

    class Meta:
        db_table = "distribuicoes"
        ordering = ("-data_distribuicao",)
        indexes = [models.Index(fields=("processo", "encerrada_em"), name="ix_dist_proc_ativa")]

    @property
    def ativa(self) -> bool:
        return self.encerrada_em is None


class NotaTecnica(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.OneToOneField(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="nota_tecnica"
    )
    prazo_entrega = models.DateField(null=True, blank=True)
    data_entrega = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "notas_tecnicas"


class Diligencia(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        ENVIADA = "enviada", "Enviada"
        RESPONDIDA = "respondida", "Respondida"
        CANCELADA = "cancelada", "Cancelada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="diligencias"
    )
    destinatario = models.CharField(max_length=300)
    descricao = models.TextField()
    data_envio = models.DateField(null=True, blank=True)
    prazo_resposta = models.DateField(null=True, blank=True)
    data_resposta = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDENTE)
    observacoes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "diligencias"
        ordering = ("-created_at",)


class ProcessoRelacionado(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="relacoes_origem"
    )
    processo_relacionado = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="relacoes_destino"
    )
    tipo = models.CharField(max_length=100, blank=True, default="")
    observacoes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "processos_relacionados"
        constraints = [
            models.UniqueConstraint(
                fields=("processo", "processo_relacionado"), name="uq_proc_relacionado"
            )
        ]

    def clean(self):
        super().clean()
        if self.processo_id and self.processo_relacionado_id and self.processo_id == self.processo_relacionado_id:
            raise ValidationError("Um processo não pode ser relacionado a si próprio.")


class TAC(models.Model):
    class Status(models.TextChoices):
        EM_NEGOCIACAO = "Em negociação", "Em negociação"
        PROPOSTO_ACEITO = "TAC proposto e aceito", "TAC proposto e aceito"
        PROPOSTO_RECUSADO = "TAC proposto e recusado", "TAC proposto e recusado"
        CELEBRADO = "Celebrado", "Celebrado"
        FINALIZADO = "Finalizado", "Finalizado"
        OUTROS = "Outros", "Outros"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo_origem = models.ForeignKey(
        ProcessoAdmissibilidade, on_delete=models.CASCADE, related_name="tacs"
    )
    # Campo legado preservado; não é usado como vínculo operacional sem reconciliação.
    processo_legado_id = models.CharField(max_length=80, null=True, blank=True)
    numero_processo = models.CharField(max_length=80, null=True, blank=True)
    processo_acusado = models.ForeignKey(
        ProcessoAcusado,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="tacs",
    )
    acusado_identificacao = models.CharField(
        max_length=300, default=TAC_ACUSADO_PENDENTE, blank=False
    )
    origem_pad = models.BooleanField(default=False)
    processo_pad = models.CharField(max_length=100, null=True, blank=True)
    processo_comunicacao_chefia = models.CharField(max_length=100, null=True, blank=True)
    cadastrado_epad = models.BooleanField(default=False)
    data_proposta = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=40, choices=Status.choices, default=Status.EM_NEGOCIACAO, db_index=True
    )
    status_legado = models.CharField(max_length=100, null=True, blank=True)
    data_status = models.DateField(null=True, blank=True)
    prazo_dias = models.IntegerField(null=True, blank=True)
    data_assinatura = models.DateField(null=True, blank=True)
    data_publicacao = models.DateField(null=True, blank=True)
    prazo_meses = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    data_limite = models.DateField(null=True, blank=True)
    data_finalizacao = models.DateField(null=True, blank=True)
    observacoes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "tacs"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("processo_origem", "status"), name="ix_tac_proc_status"),
            models.Index(fields=("data_publicacao",), name="ix_tac_publicacao"),
            models.Index(fields=("data_limite",), name="ix_tac_limite"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(prazo_dias__isnull=True) | models.Q(prazo_dias__gte=0),
                name="tacs_prazo_dias_check",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(origem_pad=False)
                    | (
                        models.Q(processo_pad__isnull=False)
                        & ~models.Q(processo_pad="")
                    )
                ),
                name="tacs_origem_pad_check",
            ),
        ]

    def clean(self):
        super().clean()
        if self.origem_pad and not (self.processo_pad or "").strip():
            raise ValidationError({"processo_pad": "Informe o número do processo PAD."})
        if self.processo_acusado_id and self.processo_origem_id:
            if self.processo_acusado.processo_id != self.processo_origem_id:
                raise ValidationError(
                    {"processo_acusado": "O acusado selecionado não pertence ao processo de admissibilidade informado."}
                )

    def save(self, *args, **kwargs):
        if self.processo_acusado_id:
            self.acusado_identificacao = self.processo_acusado.acusado.nome
        elif not self.acusado_identificacao:
            self.acusado_identificacao = TAC_ACUSADO_PENDENTE
        self.updated_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.numero_processo or f"TAC {self.pk}"


class HistoricoStatusTAC(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tac = models.ForeignKey(
        TAC, on_delete=models.SET_NULL, null=True, blank=True, related_name="historico_status"
    )
    # Mantém a identificação do TAC mesmo se o registro operacional for excluído.
    tac_id_original = models.UUIDField(db_index=True)
    status_anterior = models.CharField(max_length=40, blank=True, default="")
    status_novo = models.CharField(max_length=40)
    data_alteracao = models.DateTimeField(default=timezone.now, db_index=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historicos_status_tac",
    )
    observacao = models.TextField(blank=True, default="")

    class Meta:
        db_table = "historico_status_tac"
        ordering = ("-data_alteracao",)
        indexes = [
            models.Index(fields=("tac_id_original", "data_alteracao"), name="ix_hist_tac_data"),
            models.Index(fields=("usuario", "data_alteracao"), name="ix_hist_user_data"),
        ]


class RegistroAuditoria(models.Model):
    class Acao(models.TextChoices):
        CRIACAO = "criacao", "Criação"
        ALTERACAO = "alteracao", "Alteração"
        EXCLUSAO = "exclusao", "Exclusão"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entidade = models.CharField(max_length=80, db_index=True)
    objeto_id = models.CharField(max_length=80, db_index=True)
    acao = models.CharField(max_length=20, choices=Acao.choices)
    dados_anteriores = models.TextField(blank=True, default="")
    dados_novos = models.TextField(blank=True, default="")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos_auditoria_seap",
    )
    criado_em = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "auditoria_eventos"
        ordering = ("-criado_em",)
        indexes = [models.Index(fields=("entidade", "objeto_id", "criado_em"), name="ix_aud_ent_obj_data")]


class PerfilUsuario(models.Model):
    """Dados complementares do usuário nativo do Django para o SEAP."""
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_seap"
    )
    nome_completo = models.CharField(max_length=200)
    deve_trocar_senha = models.BooleanField(default=True)
    primeiro_acesso_em = models.DateTimeField(null=True, blank=True)
    atualizado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "usuarios_perfis"

    def __str__(self):
        return self.nome_completo
