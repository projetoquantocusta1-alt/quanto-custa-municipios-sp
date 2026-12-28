"""Dívida (RGF, Anexo 02): coluna vazia de período futuro não é dívida zero (Cordeiro-RJ, 2026)."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atualizar  # noqa: E402
from coletor import siconfi  # noqa: E402


def item(per, conta, v):
    return {"coluna": f"Até o {per}º Quadrimestre", "cod_conta": conta, "valor": v, "periodicidade": "Q"}


BASE = [item(1, "DividaConsolidadaLiquida", 85.0), item(2, "DividaConsolidadaLiquida", 62.0), item(2, "RGF2ReceitaCorrenteLiquida", 167.0),
        item(3, "LimiteDefinidoPorResolucaoDoSenadoFederal", 120.0), item(3, "LimiteDeAlerta", 108.0), item(3, "DividaConsolidadaLiquida", 0)]


def test_coluna_so_com_limites_nao_vira_divida_zero():
    d = siconfi.ler_rgf2(BASE, 2)
    assert (d["periodo"], d["dcl"], d["rcl"]) == (2, 62.0, 167.0)
    assert siconfi.ler_rgf2(BASE)["periodo"] == 2


def test_nao_le_periodo_que_ainda_nao_foi_entregue():
    assert siconfi.ler_rgf2(BASE + [item(3, "DividaConsolidada", 5.0)], 2)["periodo"] == 2


def test_relatorio_em_branco_nao_e_divida_zero_mas_divida_zero_de_verdade_vale():
    assert siconfi.ler_rgf2([item(3, "LimiteDeAlerta", 108.0), item(3, "DividaConsolidadaLiquida", 0)], 3) is None
    d = siconfi.ler_rgf2([item(3, "RGF2ReceitaCorrenteLiquida", 10.0), item(3, "DividaConsolidadaLiquida", 0)], 3)
    assert (d["periodo"], d["dcl"]) == (3, 0.0)


def test_leitura_antiga_errada_e_refeita():
    h = date(2026, 12, 25)
    ruim = {"periodo": 3, "periodicidade": "Q", "rcl": 0.0, "dcl": 0.0}
    assert atualizar.divida_suspeita(ruim, 2026, h) and atualizar.divida_suspeita(ruim, 2019, h)
    assert atualizar.divida_suspeita({"periodo": 2, "periodicidade": "S", "rcl": 9.0}, 2026, h)
    assert not atualizar.divida_suspeita({**ruim, "lido": 2}, 2026, h)
    assert not atualizar.divida_suspeita({"periodo": 3, "periodicidade": "Q", "rcl": 9.0}, 2025, h)


def test_receita_digitada_na_linha_errada_nao_vira_divida_zero():
    """Matinha-MA 2017: tudo zero e a receita no lugar do percentual."""
    assert siconfi.ler_rgf2([item(3, "PercentualDaDividaConsolidadaSobreARCL", 40808133.46), item(3, siconfi.CONTAS_RGF2["pct_dc"], 40808133.46)], 3) is None


def test_entregue_sem_valores_e_tentado_todo_dia():
    """MG e RS, 28/12/2026: o Tesouro voltou a mostrar os valores e o robô só olharia de novo dali a uma semana."""
    h, x = date(2026, 12, 28), {"falta": "2026-12-26", "v": atualizar.VERSAO_FALTA}
    assert atualizar.visto_ha_pouco(x, h, 15)
    assert not atualizar.visto_ha_pouco({**x, "sem_valores": True}, h, 15)


def test_consorcio_com_sede_na_cidade_nao_e_a_prefeitura():
    rel = lambda inst, simp: {"entregavel": "Relatório Resumido de Execução Orçamentária" + (" Simplificado" if simp else ""),
                              "periodo": 6, "status_relatorio": "HO", "instituicao": inst}
    ent = siconfi.ler_extrato([rel("Prefeitura Municipal de X - PE", True), rel("CONSÓRCIO DOS MUNICIPIOS", False)])
    assert ent["rreo"] == {6: True}
    linha = lambda inst, v: {"instituicao": inst, "coluna": siconfi.COL_EMP, "conta": "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", "valor": v}
    assert siconfi.ler_rreo2([linha("CONSORCIO Y", 5), linha("Prefeitura Municipal de X - PE", 100)])["total"][0] == 100
    assert siconfi.ler_rreo2([linha("CONSORCIO Y", 5)]) is None


def test_gasto_estranho_marca_o_erro_e_nao_a_cidade_rica():
    g = atualizar.gastos_estranhos({"2022": 4000, "2023": 4200, "2024": 4100, "2025": 71000, "2021": 300})
    assert set(g) == {"2025", "2021"} and g["2025"]["normal"] == 4150
    assert atualizar.gastos_estranhos({"2022": 25000, "2023": 29000, "2024": 67000, "2025": 65000}) == {}
