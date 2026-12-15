from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from core.models import (
    Analista,
    Distribuicao,
    HistoricoStatusTAC,
    PessoaAcusada,
    ProcessoAcusado,
    ProcessoAdmissibilidade,
    RegistroAuditoria,
    ResultadoAcusado,
    TAC,
    PerfilUsuario,
)
from core.serializers import ProcessoAdmissibilidadeSerializer


class SeapApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_superuser(
            username="admin-seap",
            email="admin@example.invalid",
            password="test-password",
        )
        PerfilUsuario.objects.create(
            usuario=self.user,
            nome_completo="Administrador SEAP",
            deve_trocar_senha=False,
        )
        self.client.force_authenticate(user=self.user)

    def make_process(self, **kwargs):
        defaults = {"sei": "50600.000001/2026-10", "objeto": "Teste"}
        defaults.update(kwargs)
        return ProcessoAdmissibilidade.objects.create(**defaults)

    def test_initial_password_must_be_changed_before_business_api_access(self):
        user_model = get_user_model()
        user = user_model.objects.create_user(
            username="primeiro-acesso",
            email="first@example.invalid",
            password="Temporary-Password-2026!",
        )
        PerfilUsuario.objects.create(
            usuario=user, nome_completo="Usuário Primeiro Acesso", deve_trocar_senha=True
        )
        self.client.force_authenticate(user=None)
        self.client.logout()
        self.client.login(username="primeiro-acesso", password="Temporary-Password-2026!")
        blocked = self.client.get(reverse("processo-list"))
        self.assertEqual(blocked.status_code, 403)

        changed = self.client.post(
            reverse("auth-change-password"),
            {
                "senha_atual": "Temporary-Password-2026!",
                "nova_senha": "New-Strong-Password-2026!",
            },
            format="json",
        )
        self.assertEqual(changed.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.perfil_seap.deve_trocar_senha)
        allowed = self.client.get(reverse("processo-list"))
        self.assertEqual(allowed.status_code, 200)

    def test_admin_can_create_user_with_hashed_temporary_password(self):
        response = self.client.post(
            reverse("usuario-list"),
            {
                "username": "novo-usuario",
                "email": "novo@example.invalid",
                "nome_completo": "Novo Usuário",
                "is_admin": False,
                "senha_provisoria": "Temporary-Strong-Password-2026!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        created_user = get_user_model().objects.get(username="novo-usuario")
        self.assertTrue(created_user.check_password("Temporary-Strong-Password-2026!"))
        self.assertTrue(created_user.perfil_seap.deve_trocar_senha)
        self.assertNotIn("senha_provisoria", response.data)
        self.assertNotIn("password", response.data)

    def test_non_admin_cannot_list_or_manage_users(self):
        ordinary = get_user_model().objects.create_user(
            username="usuario-comum", password="Strong-Password-2026!"
        )
        PerfilUsuario.objects.create(
            usuario=ordinary, nome_completo="Usuário comum", deve_trocar_senha=False
        )
        self.client.force_authenticate(user=ordinary)
        response = self.client.get(reverse("usuario-list"))
        self.assertEqual(response.status_code, 403)

    def test_health_endpoint_does_not_claim_database_connectivity(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "not-checked")

    def test_missing_entry_date_is_warning_not_creation_blocker(self):
        response = self.client.post(
            reverse("processo-list"),
            {"sei": "50600.000002/2026-20", "objeto": "Registro sem data de entrada"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(any("Data de entrada" in item for item in response.data["avisos_integridade"]))

    def test_preliminary_join_requires_joined_process_sei(self):
        process = self.make_process()
        serializer = ProcessoAdmissibilidadeSerializer(
            process,
            data={
                "sei": process.sei,
                "resultado_preliminar": ProcessoAdmissibilidade.ResultadoPreliminar.JUNTADO,
                "juntado": None,
            },
            partial=True,
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("juntado", serializer.errors)

    def test_distribution_records_historical_ips_and_moves_process_to_analysis(self):
        process = self.make_process(
            status=ProcessoAdmissibilidade.Status.AGUARDANDO_DISTRIBUICAO
        )
        analyst = Analista.objects.create(
            nome="Colaborador de teste", tipo=Analista.Tipo.COLABORADOR
        )
        response = self.client.post(
            reverse("distribuicao-list"),
            {"processo": str(process.pk), "analista": str(analyst.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["ips"])
        process.refresh_from_db()
        self.assertEqual(process.status, ProcessoAdmissibilidade.Status.EM_ANALISE)
        self.assertFalse(process.ips)

    def test_conclusion_closes_active_distribution(self):
        process = self.make_process(status=ProcessoAdmissibilidade.Status.EM_ANALISE)
        analyst = Analista.objects.create(
            nome="Servidor de teste", tipo=Analista.Tipo.SERVIDOR
        )
        distribution = Distribuicao.objects.create(
            processo=process, analista=analyst, ips=True
        )
        response = self.client.patch(
            reverse("processo-detail", args=[str(process.pk)]),
            {"status": ProcessoAdmissibilidade.Status.CONCLUIDO},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        distribution.refresh_from_db()
        self.assertIsNotNone(distribution.encerrada_em)

    def test_conclusion_is_blocked_when_any_accused_has_no_individual_result(self):
        process = self.make_process()
        accused = PessoaAcusada.objects.create(nome="Pessoa Teste", tipo=PessoaAcusada.Tipo.PF)
        link = ProcessoAcusado.objects.create(processo=process, acusado=accused)
        response = self.client.patch(
            reverse("processo-detail", args=[str(process.pk)]),
            {"status": ProcessoAdmissibilidade.Status.CONCLUIDO},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.data)
        ResultadoAcusado.objects.create(processo_acusado=link, categoria="Arquivado")
        response = self.client.patch(
            reverse("processo-detail", args=[str(process.pk)]),
            {"status": ProcessoAdmissibilidade.Status.CONCLUIDO},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_tac_creation_and_each_status_transition_are_recorded(self):
        process = self.make_process()
        accused = PessoaAcusada.objects.create(nome="Pessoa TAC", tipo=PessoaAcusada.Tipo.PF)
        link = ProcessoAcusado.objects.create(processo=process, acusado=accused)
        response = self.client.post(
            reverse("tac-list"),
            {
                "processo_origem": str(process.pk),
                "processo_acusado": str(link.pk),
                "status": TAC.Status.EM_NEGOCIACAO,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        tac_id = response.data["id"]
        self.assertEqual(response.data["acusado_identificacao"], "Pessoa TAC")
        self.assertEqual(HistoricoStatusTAC.objects.filter(tac_id_original=tac_id).count(), 1)

        response = self.client.patch(
            reverse("tac-detail", args=[tac_id]),
            {"status": TAC.Status.PROPOSTO_ACEITO, "observacao_status": "Aceito"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(HistoricoStatusTAC.objects.filter(tac_id_original=tac_id).count(), 2)
        history = HistoricoStatusTAC.objects.filter(tac_id_original=tac_id).order_by("data_alteracao")
        self.assertEqual(history.last().status_anterior, TAC.Status.EM_NEGOCIACAO)
        self.assertEqual(history.last().status_novo, TAC.Status.PROPOSTO_ACEITO)

    def test_only_one_celebrated_tac_per_accused_and_admissibility_process(self):
        process = self.make_process()
        accused = PessoaAcusada.objects.create(nome="Pessoa com TAC", tipo=PessoaAcusada.Tipo.PF)
        link = ProcessoAcusado.objects.create(processo=process, acusado=accused)
        payload = {
            "processo_origem": str(process.pk),
            "processo_acusado": str(link.pk),
            "status": TAC.Status.CELEBRADO,
            "data_assinatura": timezone.localdate().isoformat(),
        }
        first = self.client.post(reverse("tac-list"), payload, format="json")
        self.assertEqual(first.status_code, 201)
        second = self.client.post(reverse("tac-list"), payload, format="json")
        self.assertEqual(second.status_code, 400)
        self.assertIn("status", second.data)

    def test_deleting_process_accused_link_preserves_audit_and_tac_status_history(self):
        process = self.make_process()
        accused = PessoaAcusada.objects.create(nome="Pessoa vinculada", tipo=PessoaAcusada.Tipo.PF)
        link = ProcessoAcusado.objects.create(processo=process, acusado=accused)
        result = ResultadoAcusado.objects.create(
            processo_acusado=link, categoria="Arquivado após juízo de admissibilidade"
        )
        tac = TAC.objects.create(
            processo_origem=process,
            processo_acusado=link,
            status=TAC.Status.EM_NEGOCIACAO,
        )
        history = HistoricoStatusTAC.objects.create(
            tac=tac,
            tac_id_original=tac.pk,
            status_anterior="",
            status_novo=TAC.Status.EM_NEGOCIACAO,
            usuario=self.user,
        )

        response = self.client.delete(
            reverse("processo-acusado-detail", args=[str(link.pk)])
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(ResultadoAcusado.objects.filter(pk=result.pk).exists())
        self.assertFalse(TAC.objects.filter(pk=tac.pk).exists())
        history.refresh_from_db()
        self.assertIsNone(history.tac_id)
        event = RegistroAuditoria.objects.filter(
            entidade="processo_acusado", objeto_id=str(link.pk), acao="exclusao"
        ).latest("criado_em")
        self.assertIn("resultado_individual", event.dados_anteriores)
        self.assertIn("tacs", event.dados_anteriores)

    def test_process_api_creates_and_records_audit_event(self):
        response = self.client.post(
            reverse("processo-list"),
            {"sei": "50600.000009/2026-10", "objeto": "Processo auditado"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        process_id = response.data["id"]
        self.assertTrue(
            RegistroAuditoria.objects.filter(
                entidade="processo", objeto_id=process_id, acao="criacao"
            ).exists()
        )
