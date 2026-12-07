# Portfólio: Jonathan da Rocha Caetano

Analista de dados: BI, ArcGIS e ETL. Página estática publicada pelo GitHub Pages.

- `index.html`: página principal (trabalhos publicados, Fauna × GBIF, contato)
- `demos/`: painéis de demonstração (IBGE e dados simulados)
- `data/gbif.json`: dados coletados da API pública do GBIF por `tools/gbif_coleta.py`
- `data/sp.json`: malha municipal e indicadores do IBGE
- `img/`: telas dos painéis públicos e fotos das espécies (iNaturalist/GBIF, licenças CC0, CC BY e CC BY-NC, créditos na página)

Para rodar localmente: `python -m http.server` nesta pasta e abrir http://localhost:8000.
Para atualizar os dados do GBIF: `python tools/gbif_coleta.py`.
