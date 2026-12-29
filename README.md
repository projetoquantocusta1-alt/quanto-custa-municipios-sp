# Projeto Quanto Custa — Prefeituras e câmaras de São Paulo

Quanto custam as câmaras municipais e as prefeituras dos 645 municípios de São Paulo, desde 2017, corrigido pela
inflação. Endereço: https://quantocustaum.com/quanto-custa-municipios-sp/

## Fontes
- **SICONFI (Tesouro Nacional)**: RREO, Anexo 2 (despesa por função), de cada prefeitura, a cada bimestre.
  A câmara é a função "Legislativa". Começamos pelo SICONFI porque ele recebe o mesmo relatório de todas as
  prefeituras do país.
  Conferido com o TCE-CE (Fortaleza e Sobral, 2025): a Legislativa (com a parte intraorçamentária) é
  igual ao gasto da câmara, e o total sem a parte intraorçamentária é igual ao gasto total da prefeitura.
- **TCE-SP**: fornecedores de cada cidade, somados por empresa (`coletar_tce_sp.py`, workflow `tce.yml`, todo dia). A capital
  é do TCM-SP e ainda não entra.
- **TSE**: eleitos de 2016, 2020 e 2024 (ligados ao IBGE pelo nome do município).
- **IBGE**: população. **Banco Central**: IPCA.

## Limitações (explicadas também no site, em "Como calculamos")
- Sem cada nota (pelo volume, mostramos os fornecedores somados) e sem os gabinetes do prefeito e do vice.
- O RREO traz o empenhado e o liquidado por função, não o pago.
- Prefeituras que não entregam o relatório ao Tesouro ficam fora do ano e são listadas no site.

## Robô
`python atualizar.py` (todo dia, GitHub Actions). `--semanal` também baixa TSE, IBGE e IPCA. `--so-montar` só refaz o site.
Uma consulta por segundo ao SICONFI.
