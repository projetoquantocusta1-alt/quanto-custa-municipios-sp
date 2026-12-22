"""Coletor do TCE-SP: despesas (empenhos) nota a nota, via API aberta de transparência.

Fonte: https://transparencia.tce.sp.gov.br/api/json/despesas/{municipio}/{ano}/{mes}
Cada despesa: orgao, mes, evento (Empenhado/Valor Liquidado/Valor Pago/Anulação),
nr_empenho, id_fornecedor, nm_fornecedor, dt_emissao_despesa, vl_despesa.

Privacidade: pessoa física vem só como CÓDIGO INTERNO (sem CPF); empresa vem com CNPJ.

Por causa do volume (uma cidade pequena tem ~80 mil despesas/ano), NÃO guardamos cada
nota: agregamos por fornecedor e guardamos as 5 maiores notas de cada ano por município.
"""
import unicodedata
from collections import defaultdict

from . import http
from .privacidade import limpar_nome_empresa

BASE = "https://transparencia.tce.sp.gov.br/api/json"
TOP_NOTAS = 5   # maiores notas por ano, por município


def _norm(s: str) -> str:
    """minúsculas, sem acento, só letras e números — para casar slug do TCE com nome do IBGE."""
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if c.isalnum())


def _valor(v: str) -> float:
    """'43.571,08' ou '43571,08' -> 43571.08"""
    if not v:
        return 0.0
    try:
        return float(v.replace(".", "").replace(",", "."))
    except ValueError:
        return 0.0


def _fornecedor(idf: str):
    """Classifica o fornecedor: (tipo, raiz_para_agrupar, doc_para_mostrar).
    - PJ: empresa, com CNPJ (raiz = 8 primeiros dígitos, junta matriz/filiais).
    - PF: pessoa física — por privacidade, NÃO expomos nome nem documento (só código interno).
    - OUT: rótulos que não são pessoa (folha de pagamento, sem fornecedor etc.) — mostra o rótulo."""
    up = (idf or "").upper()
    partes = [p.strip() for p in (idf or "").split(" - ")]
    cod = partes[-1] if partes else ""
    if "JUR" in up:
        return "PJ", cod[:8], cod
    if "FÍSICA" in up or "FISICA" in up:
        return "PF", f"pf{cod}", None
    return "OUT", up[:50] or "outro", None


def _orgao_tipo(orgao: str) -> str:
    o = (orgao or "").upper()
    if "CÂMARA" in o or "CAMARA" in o:
        return "camara"
    if "PREFEITURA" in o:
        return "prefeitura"
    return "outro"   # autarquias, fundações, institutos de previdência etc.


def municipios() -> list[dict]:
    """[{'slug': 'adamantina', 'nome': 'Adamantina'}] — 644 (a capital é do TCM-SP, fica de fora)."""
    r = http.get(f"{BASE}/municipios", timeout=90)
    return [{"slug": m["municipio"], "nome": m.get("municipio_extenso", m["municipio"])}
            for m in r.json()]


def despesas_mes(slug: str, ano: int, mes: int) -> list[dict]:
    """Todas as despesas de um município/ano/mês (lista crua da API)."""
    r = http.get(f"{BASE}/despesas/{slug}/{ano}/{mes}", timeout=120)
    try:
        return r.json()
    except ValueError:
        return []


def agrega_ano(slug: str, ano: int) -> dict | None:
    """Lê os 12 meses e agrega: total empenhado por órgão-tipo, por fornecedor, e as 5 maiores notas.
    Retorna None se o ano não tem dado nenhum."""
    forn = defaultdict(lambda: {"nome": "", "doc": None, "tipo": "", "total": 0.0, "n": 0})
    por_tipo = defaultdict(float)     # camara/prefeitura/outro -> empenhado líquido
    maiores = []                      # (valor, nome, doc, data, empenho, orgao_tipo)
    achou = False
    for mes in range(1, 13):
        try:
            linhas = despesas_mes(slug, ano, mes)
        except Exception:
            continue
        if linhas:
            achou = True
        for d in linhas:
            ev = d.get("evento", "")
            if ev not in ("Empenhado", "Anulação"):
                continue   # empenhado líquido = empenhado - anulação (ignora liquidado/pago)
            val = _valor(d.get("vl_despesa"))
            if ev == "Anulação":
                val = -val
            tipo_org = _orgao_tipo(d.get("orgao"))
            por_tipo[tipo_org] += val
            fp, raiz, doc = _fornecedor(d.get("id_fornecedor"))
            # privacidade: PF sem nome; nome de MEI traz o CPF do dono no fim, que sai mascarado
            nome = "" if fp == "PF" else limpar_nome_empresa((d.get("nm_fornecedor") or "").strip())
            f = forn[(fp, raiz)]
            f["tipo"] = fp
            f["doc"] = doc
            if not f["nome"] and nome:
                f["nome"] = nome
            f["total"] += val
            if ev == "Empenhado":
                f["n"] += 1
                maiores.append((val, nome, doc, d.get("dt_emissao_despesa", ""),
                                d.get("nr_empenho", ""), tipo_org))
    if not achou:
        return None
    maiores = sorted((m for m in maiores if m[0] > 0), key=lambda x: -x[0])[:TOP_NOTAS]
    return {
        "empenhado": {k: round(v, 2) for k, v in por_tipo.items()},
        "fornecedores": [
            {"nome": v["nome"], "doc": v["doc"], "tipo": v["tipo"],
             "total": round(v["total"], 2), "n": v["n"]}
            for v in forn.values() if v["total"] > 0
        ],
        "maiores": [
            {"valor": round(val, 2), "fornecedor": nome, "doc": doc,
             "data": data, "empenho": emp, "orgao": org}
            for val, nome, doc, data, emp, org in maiores
        ],
    }
