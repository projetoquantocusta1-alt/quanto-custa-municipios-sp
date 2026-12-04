"""Coleta incremental do TCE-SP (nota a nota agregado) — roda no robô, de madrugada.

Para cada município: lê todos os anos pela API do TCE-SP, agrega os fornecedores entre os
anos (guarda os maiores) e as 5 maiores notas de cada ano. Grava um arquivo compacto por
município em docs/dados/forn/<ibge>.json. É incremental: a cada execução processa os que
ainda faltam (ou os mais antigos), dentro de um tempo-limite.

Volume: publicar cada nota não cabe no GitHub Pages; por isso agregamos.
Privacidade: pessoa física vem só como código interno (sem CPF); empresa com CNPJ.
"""
import argparse
import datetime
import json
import time
from pathlib import Path

import config
from coletor import tce_sp

RAIZ = Path(__file__).parent
DADOS = RAIZ / "docs" / "dados"
SAIDA = DADOS / "forn"
ANOS = list(range(config.ANO_INICIAL, datetime.date.today().year + 1))
TOP_FORN = 200          # fornecedores por município (os maiores por total)
REPROCESSAR_DIAS = 25   # relê um município já coletado só depois de tantos dias


def slug_por_ibge() -> dict[str, tuple[str, str]]:
    """{ibge: (slug_tce, nome)} casando o nome do IBGE (resumo.json do SICONFI) com o slug do TCE."""
    por_nome = {tce_sp._norm(m["nome"]): m["slug"] for m in tce_sp.municipios()}
    resumo = json.loads((DADOS / "resumo.json").read_text(encoding="utf-8"))
    mapa = {}
    for m in resumo["municipios"]:
        slug = por_nome.get(tce_sp._norm(m["nome"]))
        if slug:
            mapa[m["ibge"]] = (slug, m["nome"])
    return mapa


def _recente(arq: Path) -> bool:
    if not arq.exists():
        return False
    try:
        d = json.loads(arq.read_text(encoding="utf-8"))
        dias = (datetime.date.today() - datetime.date.fromisoformat(d["atualizado"][:10])).days
        return dias < REPROCESSAR_DIAS
    except Exception:
        return False


def coletar_municipio(slug: str) -> dict | None:
    """Todos os anos de um município, com os fornecedores agregados entre os anos."""
    anos_out, forn = {}, {}
    for ano in ANOS:
        try:
            r = tce_sp.agrega_ano(slug, ano)
        except Exception:
            r = None
        if not r:
            continue
        anos_out[str(ano)] = {"empenhado": r["empenhado"], "maiores": r["maiores"]}
        for f in r["fornecedores"]:
            k = (f["tipo"], f["doc"] or f["nome"])
            a = forn.setdefault(k, {"nome": f["nome"], "doc": f["doc"], "tipo": f["tipo"], "total": 0.0, "n": 0})
            a["total"] += f["total"]
            a["n"] += f["n"]
            if f["nome"] and not a["nome"]:
                a["nome"] = f["nome"]
    if not anos_out:
        return None
    top = sorted(forn.values(), key=lambda x: -x["total"])[:TOP_FORN]
    for t in top:
        t["total"] = round(t["total"], 2)
    return {"anos": anos_out, "fornecedores": top, "n_fornecedores": len(forn)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutos", type=float, default=110)
    ap.add_argument("--so", type=str, default=None, help="coletar só este ibge (teste)")
    a = ap.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    mapa = slug_por_ibge()
    print(f"TCE-SP: {len(mapa)} municípios casados (IBGE↔TCE) de {len(ANOS)} anos")
    t0, feitos, limite = time.time(), 0, a.minutos * 60
    alvos = [(a.so, mapa[a.so])] if a.so and a.so in mapa else sorted(mapa.items(), key=lambda kv: kv[0])
    for ibge, (slug, nome) in alvos:
        if time.time() - t0 > limite:
            print("tempo esgotado"); break
        arq = SAIDA / f"{ibge}.json"
        if _recente(arq) and not a.so:
            continue
        try:
            r = coletar_municipio(slug)
        except Exception as e:  # noqa: BLE001
            print(f"  {nome} ({ibge}): erro {type(e).__name__}: {e}"); continue
        if not r:
            continue
        out = {"ibge": ibge, "nome": nome, "slug": slug,
               "atualizado": datetime.date.today().isoformat(), **r}
        arq.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        feitos += 1
        print(f"  ok {nome} ({ibge}): {len(r['anos'])} anos, {r['n_fornecedores']} fornecedores")
    # índice do que já existe (para o site saber quais municípios têm dados)
    idx = sorted(p.stem for p in SAIDA.glob("*.json") if p.stem != "_index")
    (SAIDA / "_index.json").write_text(json.dumps(idx, separators=(",", ":")), encoding="utf-8")
    print(f"TCE-SP: {feitos} municípios nesta execução; {len(idx)} com dados no total ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
