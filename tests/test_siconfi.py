import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from coletor import siconfi  # noqa: E402


def _i(rot, conta, col, v, p=6):
    return {"rotulo": rot, "conta": conta, "coluna": col, "valor": v, "periodo": p, "instituicao": "Prefeitura X"}


def test_legislativa_soma_intra_e_total_sem_intra():
    E, I = "Total das Despesas Exceto Intra-Orçamentárias", "Total das Despesas Intra-Orçamentárias"
    itens = [
        _i(E, "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", 1000),
        _i(E, "Legislativa", "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", 90),
        _i(E, "Ação Legislativa", "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", 90),
        _i(E, "Legislativa", "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", 80),
        _i(E, "Legislativa", "DESPESAS EMPENHADAS NO BIMESTRE", 5),
        _i(I, "DESPESAS (INTRA-ORÇAMENTÁRIAS) (II)", "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", 50),
        _i(I, "Legislativa", "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", 10),
        _i(I, "Legislativa", "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", 10),
    ]
    r = siconfi.ler_rreo2(itens)
    assert r["funcoes"]["Legislativa"][:2] == [100, 90]
    assert r["total"][0] == 1000 and "Ação Legislativa" not in r["funcoes"]


def test_vazio():
    assert siconfi.ler_rreo2([]) is None


def _e(nome, p, status="HO", inst="Prefeitura Municipal de X", per="B"):
    return {"entregavel": nome, "periodo": p, "status_relatorio": status, "instituicao": inst, "periodicidade": per}


def test_extrato_reconhece_simplificado_e_ignora_camara():
    R, G = "Relatório Resumido de Execução Orçamentária", "Relatório de Gestão Fiscal"
    r = siconfi.ler_extrato([
        _e(R, 1), _e(R + " Simplificado", 2, "RE"), _e(R, 3, None), _e("MSC Agregada", 4, None, per="M"),
        _e(G + " Simplificado", 1, per="S"), _e(G + " Simplificado", 2, inst="Câmara de Vereadores de X", per="S")])
    assert r == {"rreo": {1: False, 2: True}, "rgf": {("S", 1): True}}


def _coletar(monkeypatch, tmp_path, extrato, dados, antes, ano=2024):
    from datetime import date
    import json
    import atualizar as A
    monkeypatch.setattr(A, "BRUTOS", tmp_path)
    monkeypatch.setattr(A, "entes", lambda h: [{"ibge": "1", "nome": "X"}])
    monkeypatch.setattr(A.config, "ANO_INICIAL", ano)
    def ent(i, a):
        if extrato is None:
            raise RuntimeError("fora")
        return {"rreo": extrato if a == ano else {}, "rgf": {}}
    monkeypatch.setattr(siconfi, "entregas", ent)
    monkeypatch.setattr(siconfi, "rreo2", lambda i, a, p, s=False: dados.get((p, s)))
    A.gravar(tmp_path / "siconfi" / "1.json", {str(ano): antes} if antes else {})
    A.coletar_siconfi(date(2026, 12, 22), 60)
    return json.loads((tmp_path / "siconfi" / "1.json").read_text()).get(str(ano)), A


def test_falta_antiga_e_conferida_de_novo_e_acha_o_simplificado(monkeypatch, tmp_path):
    x, _ = _coletar(monkeypatch, tmp_path, {6: True}, {(6, True): {"periodo": 6}}, {"falta": "2026-12-20"})
    assert x["periodo"] == 6


def test_falta_so_com_extrato(monkeypatch, tmp_path):
    x, A = _coletar(monkeypatch, tmp_path, {1: False}, {}, None)
    assert A.falta_confirmada(x) and x["ate"] == 1
    assert not A.falta_confirmada({"falta": "2026-12-11"})                   # anotada pela regra antiga
    x, A = _coletar(monkeypatch, tmp_path, {6: True}, {}, None)              # entregou, mas a API não trouxe valores
    assert x["sem_valores"] and not A.falta_confirmada(x)


def test_erro_de_consulta_nao_vira_falta(monkeypatch, tmp_path):
    x, _ = _coletar(monkeypatch, tmp_path, None, {}, {"falta": "2026-12-01"})
    assert x == {"falta": "2026-12-01"}


def _reler(monkeypatch, tmp_path, entrega, antes, novo):
    from datetime import date
    import json
    import atualizar as A
    chamadas = []
    monkeypatch.setattr(A, "BRUTOS", tmp_path)
    monkeypatch.setattr(A, "entes", lambda h: [{"ibge": "1", "nome": "X"}])
    monkeypatch.setattr(A.http, "get", lambda u, **k: type("R", (), {"json": lambda s: {"anos": {"2025": {"municipios": {"1": [entrega, 1.0, "2026-12-22"]}}}}})())
    monkeypatch.setattr(siconfi, "entregas", lambda i, a: chamadas.append(i) or {"rreo": {6: False}, "rgf": {}})
    monkeypatch.setattr(siconfi, "rreo2", lambda i, a, p, s=False: novo and dict(novo))
    A.gravar(tmp_path / "siconfi" / "1.json", {"2025": antes})
    A.reler_retificados(date(2026, 12, 23))
    A.reler_retificados(date(2026, 12, 23))                       # a segunda vez não pode repetir a consulta
    return json.loads((tmp_path / "siconfi" / "1.json").read_text())["2025"], len(chamadas)


ANTES = {"periodo": 6, "total": [100.0, 0, 0], "baixado_em": "2026-11-16"}


def test_retificado_depois_da_coleta_e_relido_uma_vez(monkeypatch, tmp_path):
    x, n = _reler(monkeypatch, tmp_path, "2026-12-10T12:00:00Z", ANTES, {"periodo": 6, "total": [80.0, 0, 0]})
    assert x["total"][0] == 80 and x["baixado_em"] == "2026-12-23" and n == 1


def test_entrega_anterior_a_coleta_nao_e_relida(monkeypatch, tmp_path):
    assert _reler(monkeypatch, tmp_path, "2026-05-10T12:00:00Z", ANTES, {"periodo": 6, "total": [80.0, 0, 0]}) == (ANTES, 0)


def test_releitura_vazia_mantem_o_valor(monkeypatch, tmp_path):
    x, n = _reler(monkeypatch, tmp_path, "2026-12-10T12:00:00Z", ANTES, None)
    assert x == ANTES and n == 2                                  # e tenta de novo na próxima


def test_nao_entregou_e_conferido_de_novo_todo_dia_nos_anos_recentes():
    from datetime import date
    import atualizar
    x = {"falta": "2026-12-22", "v": atualizar.VERSAO_FALTA}
    assert atualizar.visto_ha_pouco(x, date(2026, 12, 22), 3)            # no mesmo dia, não repete
    assert not atualizar.visto_ha_pouco(x, date(2026, 12, 23), 3)        # no dia seguinte, confere
    assert atualizar.visto_ha_pouco(x, date(2026, 12, 28), 15)           # ano antigo: espera uma semana
    assert not atualizar.visto_ha_pouco(x, date(2026, 12, 29), 15)
