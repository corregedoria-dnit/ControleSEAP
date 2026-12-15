from rest_framework import serializers

from domain.tac import normalize_tac_deadlines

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


class PessoaAcusadaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PessoaAcusada
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at")


class ProcessoAcusadoSerializer(serializers.ModelSerializer):
    acusado_nome = serializers.CharField(source="acusado.nome", read_only=True)
    acusado_tipo = serializers.CharField(source="acusado.tipo", read_only=True)

    class Meta:
        model = ProcessoAcusado
        fields = "__all__"
        read_only_fields = ("id", "created_at", "acusado_nome", "acusado_tipo")

    def validate(self, attrs):
        processo = attrs.get("processo", getattr(self.instance, "processo", None))
        acusado = attrs.get("acusado", getattr(self.instance, "acusado", None))
        if processo and acusado:
            qs = ProcessoAcusado.objects.filter(processo=processo, acusado=acusado)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Esse acusado já está vinculado ao processo de admissibilidade."
                )
        return attrs


class ResultadoAcusadoSerializer(serializers.ModelSerializer):
    acusado_nome = serializers.CharField(
        source="processo_acusado.acusado.nome", read_only=True
    )
    processo_sei = serializers.CharField(
        source="processo_acusado.processo.sei", read_only=True
    )

    class Meta:
        model = ResultadoAcusado
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "acusado_nome", "processo_sei")

    def validate_processo_acusado(self, value):
        qs = ResultadoAcusado.objects.filter(processo_acusado=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Esse acusado já possui resultado individual neste processo.")
        return value


class DistribuicaoSerializer(serializers.ModelSerializer):
    analista_nome = serializers.CharField(source="analista.nome", read_only=True)
    alerta_afastamento = serializers.SerializerMethodField()
    ips = serializers.BooleanField(read_only=True)
    encerrada_em = serializers.DateTimeField(read_only=True)
    usuario_distribuidor = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Distribuicao
        fields = "__all__"
        read_only_fields = (
            "id",
            "data_distribuicao",
            "ips",
            "encerrada_em",
            "usuario_distribuidor",
            "analista_nome",
            "alerta_afastamento",
        )

    def get_alerta_afastamento(self, obj):
        if obj.analista.em_afastamento:
            return "Analista em afastamento na data atual. A distribuição não foi bloqueada."
        return ""

    def validate(self, attrs):
        processo = attrs.get("processo")
        analista = attrs.get("analista")
        if analista and not analista.ativo:
            raise serializers.ValidationError({"analista": "O analista está inativo."})
        if processo and processo.status in (
            ProcessoAdmissibilidade.Status.CONCLUIDO,
            ProcessoAdmissibilidade.Status.SUSPENSO,
        ):
            raise serializers.ValidationError(
                {"processo": "Não é possível distribuir um processo concluído ou suspenso."}
            )
        if processo and Distribuicao.objects.filter(
            processo=processo, encerrada_em__isnull=True
        ).exists():
            raise serializers.ValidationError(
                {"processo": "O processo já possui uma distribuição ativa."}
            )
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        analyst = validated_data["analista"]
        validated_data["ips"] = analyst.tipo == Analista.Tipo.SERVIDOR
        if request and request.user.is_authenticated:
            validated_data["usuario_distribuidor"] = request.user
        return super().create(validated_data)


class NotaTecnicaSerializer(serializers.ModelSerializer):
    processo_sei = serializers.CharField(source="processo.sei", read_only=True)

    class Meta:
        model = NotaTecnica
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "processo_sei")

    def validate_processo(self, value):
        qs = NotaTecnica.objects.filter(processo=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("O processo já possui uma nota técnica cadastrada.")
        return value


class DiligenciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Diligencia
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_destinatario(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Informe um único destinatário.")
        return value.strip()


class ProcessoRelacionadoSerializer(serializers.ModelSerializer):
    processo_sei = serializers.CharField(source="processo.sei", read_only=True)
    processo_relacionado_sei = serializers.CharField(
        source="processo_relacionado.sei", read_only=True
    )

    class Meta:
        model = ProcessoRelacionado
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "processo_sei",
            "processo_relacionado_sei",
        )

    def validate(self, attrs):
        origem = attrs.get("processo", getattr(self.instance, "processo", None))
        destino = attrs.get(
            "processo_relacionado", getattr(self.instance, "processo_relacionado", None)
        )
        if origem and destino and origem.pk == destino.pk:
            raise serializers.ValidationError("Um processo não pode ser relacionado a si próprio.")
        if origem and destino:
            qs = ProcessoRelacionado.objects.filter(
                processo=origem, processo_relacionado=destino
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError("Essa relação entre processos já está cadastrada.")
        return attrs


class AnalistaSerializer(serializers.ModelSerializer):
    em_afastamento = serializers.BooleanField(read_only=True)

    class Meta:
        model = Analista
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "em_afastamento")


class ProcessoAdmissibilidadeSerializer(serializers.ModelSerializer):
    vinculos_acusados = ProcessoAcusadoSerializer(many=True, read_only=True)
    avisos_integridade = serializers.SerializerMethodField()

    class Meta:
        model = ProcessoAdmissibilidade
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "ips", "vinculos_acusados", "avisos_integridade")

    def get_avisos_integridade(self, obj):
        warnings = []
        if not obj.data_entrada:
            warnings.append("Data de entrada não informada; o processo não entra em cálculos de tempo de tramitação.")
        if not obj.data_conhecimento:
            warnings.append("Data de conhecimento não informada; a prescrição não pode ser calculada.")
        return warnings

    def validate(self, attrs):
        instance = self.instance
        result = attrs.get(
            "resultado_preliminar",
            instance.resultado_preliminar if instance else "",
        )
        joined = attrs.get("juntado", instance.juntado if instance else None)

        if result == ProcessoAdmissibilidade.ResultadoPreliminar.JUNTADO and not joined:
            raise serializers.ValidationError(
                {"juntado": "Informe o SEI do processo ao qual houve juntada."}
            )
        if result and result != ProcessoAdmissibilidade.ResultadoPreliminar.JUNTADO and joined:
            raise serializers.ValidationError(
                {"juntado": "O campo juntado deve ficar vazio para os outros resultados preliminares."}
            )

        status = attrs.get("status", instance.status if instance else ProcessoAdmissibilidade.Status.CADASTRADO)
        if status == ProcessoAdmissibilidade.Status.CONCLUIDO and instance:
            incomplete = ProcessoAcusado.objects.filter(
                processo=instance, resultado_individual__isnull=True
            ).exists()
            if incomplete:
                raise serializers.ValidationError(
                    {"status": "Não é possível concluir: existem acusados sem resultado individual registrado."}
                )

        if status == ProcessoAdmissibilidade.Status.EM_ANALISE:
            process = instance
            if process is None or not Distribuicao.objects.filter(
                processo=process, encerrada_em__isnull=True
            ).exists():
                raise serializers.ValidationError(
                    {"status": "Para colocar o processo em análise, primeiro registre a distribuição a um analista."}
                )
        return attrs


class HistoricoStatusTACSerializer(serializers.ModelSerializer):
    usuario_nome = serializers.CharField(source="usuario.get_full_name", read_only=True)

    class Meta:
        model = HistoricoStatusTAC
        fields = "__all__"
        read_only_fields = ("id", "tac", "tac_id_original", "status_anterior", "status_novo", "data_alteracao", "usuario", "observacao")


class TACSerializer(serializers.ModelSerializer):
    processo_acusado = serializers.PrimaryKeyRelatedField(
        queryset=ProcessoAcusado.objects.select_related("processo", "acusado").all(),
        allow_null=True,
        required=False,
    )
    processo_origem_sei = serializers.CharField(source="processo_origem.sei", read_only=True)
    historico_status = HistoricoStatusTACSerializer(many=True, read_only=True)

    class Meta:
        model = TAC
        fields = "__all__"
        read_only_fields = (
            "id",
            "processo_legado_id",
            "status_legado",
            "data_status",
            "prazo_dias",
            "acusado_identificacao",
            "created_at",
            "updated_at",
            "processo_origem_sei",
            "historico_status",
        )

    def validate(self, attrs):
        instance = self.instance
        request = self.context.get("request")
        processo = attrs.get("processo_origem", getattr(instance, "processo_origem", None))
        acusado_vinculo = attrs.get(
            "processo_acusado", getattr(instance, "processo_acusado", None)
        )

        if instance and processo and processo.pk != instance.processo_origem_id:
            raise serializers.ValidationError(
                {"processo_origem": "O processo de admissibilidade de um TAC não pode ser alterado após o cadastro."}
            )

        if acusado_vinculo is None and not (
            request and request.user.is_authenticated and request.user.is_staff
        ):
            raise serializers.ValidationError(
                {"processo_acusado": "Selecione o acusado titular do TAC."}
            )
        if acusado_vinculo and processo and acusado_vinculo.processo_id != processo.pk:
            raise serializers.ValidationError(
                {"processo_acusado": "O acusado selecionado não pertence ao processo informado."}
            )

        merged = {
            "status": attrs.get("status", instance.status if instance else TAC.Status.EM_NEGOCIACAO),
            "data_publicacao": attrs.get("data_publicacao", instance.data_publicacao if instance else None),
            "prazo_meses": attrs.get("prazo_meses", instance.prazo_meses if instance else None),
            "data_limite": attrs.get("data_limite", instance.data_limite if instance else None),
            "data_assinatura": attrs.get("data_assinatura", instance.data_assinatura if instance else None),
            "data_finalizacao": attrs.get("data_finalizacao", instance.data_finalizacao if instance else None),
        }
        try:
            normalized = normalize_tac_deadlines(merged)
        except ValueError as exc:
            raise serializers.ValidationError({"prazo": str(exc)}) from exc

        attrs.update(normalized)
        origem_pad = attrs.get("origem_pad", instance.origem_pad if instance else False)
        processo_pad = attrs.get("processo_pad", instance.processo_pad if instance else "")
        if origem_pad and not str(processo_pad or "").strip():
            raise serializers.ValidationError(
                {"processo_pad": "Informe o número do processo PAD quando a origem for um PAD."}
            )
        if not origem_pad:
            attrs["processo_pad"] = None

        if normalized["status"] == TAC.Status.CELEBRADO and acusado_vinculo and processo:
            qs = TAC.objects.filter(
                processo_origem=processo,
                processo_acusado=acusado_vinculo,
                status=TAC.Status.CELEBRADO,
            )
            if instance:
                qs = qs.exclude(pk=instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"status": "Esse acusado já possui um TAC celebrado neste processo de admissibilidade."}
                )
        return attrs


from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ObjectDoesNotExist, ValidationError as DjangoValidationError
from django.utils import timezone


class UsuarioAdminSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    nome_completo = serializers.CharField(max_length=200)
    is_admin = serializers.BooleanField(required=False, default=False)
    is_active = serializers.BooleanField(required=False, default=True)
    senha_provisoria = serializers.CharField(
        write_only=True, required=False, min_length=12, trim_whitespace=False
    )

    def to_representation(self, instance):
        try:
            profile = instance.perfil_seap
        except ObjectDoesNotExist:
            profile = None
        return {
            "id": instance.pk,
            "username": instance.username,
            "email": instance.email,
            "nome_completo": profile.nome_completo if profile else instance.get_full_name(),
            "is_admin": bool(instance.is_staff or instance.is_superuser),
            "is_active": instance.is_active,
            "deve_trocar_senha": profile.deve_trocar_senha if profile else True,
        }

    def validate_username(self, value):
        queryset = get_user_model().objects.filter(username=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Esse nome de usuário já está cadastrado.")
        return value

    def validate(self, attrs):
        password = attrs.get("senha_provisoria")
        if self.instance is None and not password:
            raise serializers.ValidationError(
                {"senha_provisoria": "Informe a senha provisória inicial."}
            )
        if password:
            candidate = get_user_model()(
                username=attrs.get("username", getattr(self.instance, "username", ""))
            )
            try:
                validate_password(password, user=candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    {"senha_provisoria": list(exc.messages)}
                ) from exc
        return attrs

    def create(self, validated_data):
        user_model = get_user_model()
        password = validated_data.pop("senha_provisoria")
        user = user_model.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=password,
            is_staff=validated_data.get("is_admin", False),
            is_active=validated_data.get("is_active", True),
        )
        from .models import PerfilUsuario
        PerfilUsuario.objects.create(
            usuario=user,
            nome_completo=validated_data["nome_completo"],
            deve_trocar_senha=True,
        )
        return user

    def update(self, instance, validated_data):
        from .models import PerfilUsuario
        profile, _ = PerfilUsuario.objects.get_or_create(
            usuario=instance,
            defaults={"nome_completo": instance.get_full_name() or instance.username},
        )
        instance.username = validated_data.get("username", instance.username)
        instance.email = validated_data.get("email", instance.email)
        instance.is_staff = validated_data.get("is_admin", instance.is_staff)
        instance.is_active = validated_data.get("is_active", instance.is_active)
        profile.nome_completo = validated_data.get("nome_completo", profile.nome_completo)
        if "senha_provisoria" in validated_data:
            instance.set_password(validated_data["senha_provisoria"])
            profile.deve_trocar_senha = True
            profile.primeiro_acesso_em = None
        instance.save()
        profile.atualizado_em = timezone.now()
        profile.save()
        return instance


class MeuPerfilSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    nome_completo = serializers.CharField(max_length=200, required=False)

    def to_representation(self, instance):
        try:
            profile = instance.perfil_seap
        except ObjectDoesNotExist:
            profile = None
        return {
            "id": instance.pk,
            "username": instance.username,
            "email": instance.email,
            "nome_completo": profile.nome_completo if profile else instance.get_full_name(),
            "is_admin": bool(instance.is_staff or instance.is_superuser),
            "deve_trocar_senha": profile.deve_trocar_senha if profile else True,
        }

    def update(self, instance, validated_data):
        from .models import PerfilUsuario
        profile, _ = PerfilUsuario.objects.get_or_create(
            usuario=instance,
            defaults={"nome_completo": instance.get_full_name() or instance.username},
        )
        if "email" in validated_data:
            instance.email = validated_data["email"]
            instance.save(update_fields=["email"])
        if "nome_completo" in validated_data:
            profile.nome_completo = validated_data["nome_completo"]
            profile.atualizado_em = timezone.now()
            profile.save(update_fields=["nome_completo", "atualizado_em"])
        return instance
