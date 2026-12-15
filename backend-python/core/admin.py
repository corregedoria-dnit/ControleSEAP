from django.contrib import admin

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
    RegistroAuditoria,
    ResultadoAcusado,
    TAC,
)


@admin.register(ProcessoAdmissibilidade)
class ProcessoAdmin(admin.ModelAdmin):
    list_display = ("sei", "data_entrada", "status", "data_conhecimento")
    list_filter = ("status", "uf")
    search_fields = ("sei", "objeto", "unidade_origem")


@admin.register(TAC)
class TACAdmin(admin.ModelAdmin):
    list_display = ("numero_processo", "processo_origem", "acusado_identificacao", "status", "data_limite")
    list_filter = ("status", "origem_pad", "cadastrado_epad")
    search_fields = ("numero_processo", "processo_origem__sei", "acusado_identificacao")


admin.site.register(PessoaAcusada)
admin.site.register(ProcessoAcusado)
admin.site.register(ResultadoAcusado)
admin.site.register(Analista)
admin.site.register(Distribuicao)
admin.site.register(NotaTecnica)
admin.site.register(Diligencia)
admin.site.register(ProcessoRelacionado)
admin.site.register(HistoricoStatusTAC)
admin.site.register(RegistroAuditoria)

from .models import PerfilUsuario

admin.site.register(PerfilUsuario)
