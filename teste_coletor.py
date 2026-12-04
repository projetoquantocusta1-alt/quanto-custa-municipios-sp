import time, json
from coletor import tce_sp

print("municipios:", end=" ")
muns = tce_sp.municipios()
print(len(muns), "| ex:", muns[:2])

slug = "adamantina"
for ano in [2024, 2023]:
    t0 = time.time()
    r = tce_sp.agrega_ano(slug, ano)
    dt = time.time() - t0
    if r is None:
        print(f"{ano}: sem dado ({dt:.0f}s)"); continue
    j = json.dumps(r, ensure_ascii=False)
    print(f"\n{ano}: {dt:.0f}s | fornecedores={len(r['fornecedores'])} | empenhado por tipo={r['empenhado']} | JSON {len(j)} bytes")
    print("  5 maiores notas:", json.dumps(r["maiores"], ensure_ascii=False)[:900])
    print("  3 fornecedores (amostra):", json.dumps(r["fornecedores"][:3], ensure_ascii=False))
