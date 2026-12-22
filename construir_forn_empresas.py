"""Resumo compacto de EMPRESAS (fornecedores PJ) de São Paulo, para a página nacional.

Lê docs/dados/forn/<ibge>.json (já agregado por fornecedor, do TCE-SP) e grava um arquivo
pequeno no mesmo formato do Ceará:

    docs/dados/forn_empresas.json
    { "uf":"SP", "fonte":"TCE-SP (empenhos)", "atualizado":"AAAA-MM-DD",
      "empresas":[ {"d":"07411531","n":"...","t":total_mil,"nc":n_cidades,"c":[["Cidade",mil,n],...]}, ...] }

Só EMPRESAS (PJ com CNPJ). Pessoa física e rótulos (folha etc.) ficam de fora. Valores em R$ mil.
"""
import json
import datetime
from collections import defaultdict
from pathlib import Path

from coletor.privacidade import limpar_json, limpar_nome_empresa

RAIZ = Path(__file__).parent
FORN = RAIZ / "docs" / "dados" / "forn"
SAIDA = RAIZ / "docs" / "dados" / "forn_empresas.json"
MAX_CIDADES = 645
PISO_MIL = 100.0


def main():
    emp: dict[str, dict] = {}   # raiz -> {"n":nome, "cid":{cidade:[total_mil,n]}}
    cidades = 0
    for arq in sorted(FORN.glob("*.json")):
        if arq.stem == "_index":
            continue
        try:
            d = json.loads(arq.read_text(encoding="utf-8"))
        except Exception:
            continue
        cidade = d.get("nome") or arq.stem
        cidades += 1
        for f in d.get("fornecedores", []):
            if f.get("tipo") != "PJ":
                continue
            doc = "".join(ch for ch in str(f.get("doc") or "") if ch.isdigit())
            if len(doc) < 8:
                continue
            raiz = doc[:8]
            e = emp.setdefault(raiz, {"n": "", "cid": {}})
            nm = limpar_nome_empresa((f.get("nome") or "").strip())
            if nm and len(nm) > len(e["n"]):
                e["n"] = nm
            tot_mil = round(float(f.get("total") or 0) / 1000, 1)
            cur = e["cid"].get(cidade, [0.0, 0])
            e["cid"][cidade] = [round(cur[0] + tot_mil, 1), cur[1] + int(f.get("n") or 0)]

    empresas = []
    for raiz, e in emp.items():
        total = round(sum(v[0] for v in e["cid"].values()), 1)
        if total < PISO_MIL:
            continue
        nc = len(e["cid"])
        nn = sum(v[1] for v in e["cid"].values())
        cids = sorted(e["cid"].items(), key=lambda kv: -kv[1][0])[:MAX_CIDADES]
        empresas.append({"d": raiz, "n": e["n"], "t": total, "nc": nc, "nn": nn,
                         "c": [[c, v[0], v[1]] for c, v in cids]})
    empresas.sort(key=lambda x: -x["t"])

    out = {
        "uf": "SP", "fonte": "TCE-SP (empenhos)",
        "atualizado": datetime.date.today().isoformat(),
        "empresas": empresas,
    }
    SAIDA.write_text(json.dumps(limpar_json(out),   # nome de MEI traz o CPF do dono
                                 ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    kb = SAIDA.stat().st_size / 1024
    print(f"SP: {cidades} cidades, {len(empresas)} empresas -> {SAIDA.name} ({kb:.0f} KB)")


if __name__ == "__main__":
    main()
