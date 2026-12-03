"""Sondagem do TCE-SP: privacidade (pessoa física), eventos, órgãos, volume e anos.
Roda no robô. Só imprime no log."""
import urllib.request, json, re
from collections import Counter

H = {"User-Agent": "ProjetoQuantoCusta/1.0 (dados abertos)"}
BASE = "https://transparencia.tce.sp.gov.br"

def get(url, limite=8_000_000):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=90) as r:
            return r.status, r.read(limite).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, f"HTTPError {e.reason}"
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def despesas(slug, ano, mes):
    st, body = get(f"{BASE}/api/json/despesas/{slug}/{ano}/{mes}")
    if st != 200:
        return None, f"{st}: {body[:80]}"
    try:
        return json.loads(body), None
    except Exception as e:
        return None, f"JSON falhou (bytes={len(body)}): {e}"

SLUG = "adamantina"  # município pequeno, para o ano inteiro caber rápido
print(f"===== Município de teste: {SLUG} =====")

# 1) anos disponíveis (checa 2017..2025 no mês 1)
print("\n[anos] (mês 1)")
for ano in range(2017, 2026):
    j, err = despesas(SLUG, ano, 1)
    print(f"   {ano}: {'%d registros' % len(j) if j is not None else err}")

# 2) ano inteiro 2024: volume, eventos, órgãos, tipos de fornecedor
print("\n[2024 inteiro]")
total = 0
eventos, orgaos, tipos_forn = Counter(), Counter(), Counter()
pf_amostras, bytes_total = [], 0
for mes in range(1, 13):
    j, err = despesas(SLUG, 2024, mes)
    if j is None:
        print(f"   mês {mes}: {err}"); continue
    total += len(j)
    for d in j:
        eventos[d.get("evento")] += 1
        orgaos[d.get("orgao")] += 1
        idf = d.get("id_fornecedor", "")
        tipo = idf.split(" - ")[1] if " - " in idf else idf[:20]
        tipos_forn[tipo] += 1
        if "FÍSICA" in idf.upper() or "FISICA" in idf.upper() or "CPF" in idf.upper():
            if len(pf_amostras) < 8:
                pf_amostras.append(idf)
print(f"   total de despesas em 2024: {total}")
print(f"   eventos: {dict(eventos)}")
print(f"   órgãos: {dict(orgaos)}")
print(f"   tipos de fornecedor: {dict(tipos_forn)}")
print(f"   AMOSTRAS de pessoa física (checar se há CPF): {pf_amostras}")

# 3) um registro completo (todas as chaves)
j, _ = despesas(SLUG, 2024, 1)
if j:
    print(f"\n[registro completo] chaves: {list(j[0].keys())}")
    print(f"   exemplo: {json.dumps(j[0], ensure_ascii=False)}")
print("\n===== fim =====")
