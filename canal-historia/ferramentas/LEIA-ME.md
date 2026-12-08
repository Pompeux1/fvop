# Ferramentas de produção

Scripts usados para gerar a prévia do vídeo 01.

- `basemap.py`: mapa-base mundial com relevo (AWS Terrain Tiles z4 + Natural Earth).
- `basemap2.py`: camada de detalhe (z7) para os zooms na Rússia europeia.
- `render.py`: motor de animação (câmera, territórios, rótulos, pílula do ano, painel de área igual, vinheta). Use `python3 render.py still 12.5` para um quadro e `run.sh` para o vídeo inteiro.
- `yt2.py`: coleta títulos e visualizações do YouTube (pesquisa de temas).

Dependências: `pip install pyshp shapely pycairo numpy pillow` e ffmpeg.
Os caminhos dos dados estão no topo de cada script (variável `S`).
