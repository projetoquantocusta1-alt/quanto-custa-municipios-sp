"""Teste de viabilidade do TCE-SP (roda no robô). Descobre o endpoint de despesas,
os campos de cada despesa e os anos cobertos. Só imprime no log."""
import urllib.request, json, re

H = {"User-Agent": "ProjetoQuantoCusta/1.0 (painel de transparencia; dados abertos)"}
BASE = "https://transparencia.tce.sp.gov.br"   # sem www (o www tem certificado inválido)

def get(url, limite=1_200_000):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(limite).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, "", f"HTTPError {e.reason}"
    except Exception as e:
        return None, "", f"{type(e).__name__}: {e}"

print("========== 1) procurar o padrão de despesas na documentação ==========")
st, ct, html = get(BASE + "/apis")
print("doc /apis:", st, "bytes", len(html))
padroes = sorted(set(re.findall(r'/api/[A-Za-z0-9/_{}.-]+', html)))
for p in padroes:
    print("   endpoint citado na doc:", p)
for m in sorted(set(re.findall(r'[^\s"<>]{0,30}despesa[^\s"<>]{0,70}', html, re.I)))[:20]:
    print("   menção 'despesa':", m.strip())

print("\n========== 2) lista de municípios ==========")
st, ct, body = get(BASE + "/api/json/municipios")
muns = json.loads(body) if st == 200 else []
print("municipios:", st, "| total:", len(muns), "| exemplos:", muns[:3])
slug = next((m["municipio"] for m in muns if m.get("municipio") == "campinas"), (muns[0]["municipio"] if muns else "campinas"))
print("usando slug:", slug)

print("\n========== 3) despesas: padrões e anos ==========")
candidatos = [
    f"/api/json/despesas/{slug}/2024/1",
    f"/api/json/despesas/{slug}/2025/1",
    f"/api/json/despesas/{slug}/2023/1",
    f"/api/json/despesas/{slug}/2019/1",
    f"/api/json/despesas/{slug}/2024",
    f"/api/json/despesa/{slug}/2024/1",
]
for path in candidatos:
    st, ct, body = get(BASE + path, 2_000_000)
    if st == 200:
        try:
            j = json.loads(body)
            n = len(j) if isinstance(j, list) else 1
            amostra = (j[0] if j else {}) if isinstance(j, list) else j
            print(f"[OK] {path}  -> {n} registros")
            if isinstance(amostra, dict):
                print(f"     campos: {list(amostra.keys())}")
                print(f"     1º registro: {json.dumps(amostra, ensure_ascii=False)[:1500]}")
        except Exception as e:
            print(f"[OK não-JSON] {path}: {body[:300]}")
    else:
        print(f"[{st}] {path}  -> {body[:160]}")

print("\n========== fim ==========")
