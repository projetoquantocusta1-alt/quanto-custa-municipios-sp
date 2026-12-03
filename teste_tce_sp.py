"""Teste de viabilidade do TCE-SP (roda no robô do GitHub, onde a rede gov é liberada).
Objetivo: descobrir os endpoints reais da API de transparência do TCE-SP, quais anos ela
cobre e quais campos traz cada despesa (empenho, fornecedor, data, evento). Só imprime no log.
"""
import urllib.request, json, sys

UA = "ProjetoQuantoCusta/1.0 (teste de viabilidade; painel de transparencia com dados abertos)"

def pega(url, limite=3000, aceita="application/json, text/html;q=0.9, */*;q=0.8"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": aceita})
    try:
        with urllib.request.urlopen(req, timeout=50) as r:
            ct = r.headers.get("Content-Type", "")
            body = r.read(500_000).decode("utf-8", "ignore")
            print(f"[OK {r.status}] {url}\n    content-type: {ct} | bytes lidos: {len(body)}")
            # se for JSON, mostra as chaves do primeiro registro
            amostra = body[:limite]
            try:
                j = json.loads(body)
                if isinstance(j, list) and j:
                    print(f"    JSON lista com {len(j)} itens; chaves do 1º: {list(j[0].keys()) if isinstance(j[0], dict) else type(j[0]).__name__}")
                    print(f"    1º item: {json.dumps(j[0], ensure_ascii=False)[:limite]}")
                elif isinstance(j, dict):
                    print(f"    JSON objeto; chaves: {list(j.keys())}")
                    print(f"    começo: {json.dumps(j, ensure_ascii=False)[:limite]}")
            except Exception:
                print(f"    (não-JSON) começo: {amostra}")
            print()
            return body
    except urllib.error.HTTPError as e:
        print(f"[HTTP {e.code}] {url} -> {e.reason}\n")
    except Exception as e:
        print(f"[ERRO] {url} -> {type(e).__name__}: {e}\n")
    return None

print("========== 1) página de documentação das APIs ==========")
pega("https://www.transparencia.tce.sp.gov.br/apis", 7000)
pega("https://transparencia.tce.sp.gov.br/apis", 7000)

print("========== 2) lista de municípios (candidatos) ==========")
for u in [
    "https://www.transparencia.tce.sp.gov.br/api/json/municipios",
    "https://transparencia.tce.sp.gov.br/api/json/municipios",
    "https://www.transparencia.tce.sp.gov.br/api/municipios",
    "https://www.transparencia.tce.sp.gov.br/api/json/despesas/municipios",
]:
    pega(u, 1500)

print("========== 3) despesas de um município (candidatos: código, ano, mês) ==========")
for u in [
    "https://www.transparencia.tce.sp.gov.br/api/json/despesas/1/2025/1",
    "https://www.transparencia.tce.sp.gov.br/api/json/despesas/1/2024/1",
    "https://www.transparencia.tce.sp.gov.br/api/json/despesas/1/2019/1",
    "https://www.transparencia.tce.sp.gov.br/api/json/despesas/CAMPINAS/2024/1",
]:
    pega(u, 2500)

print("========== fim ==========")
