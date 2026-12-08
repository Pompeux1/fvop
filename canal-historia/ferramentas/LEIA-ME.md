# Ferramentas de produção

Scripts usados para gerar as prévias do vídeo 01.

## v3 (estética "atlas pintado"; é a atual)
- `basemap3.py`: mapa-base colorido. Reprojeta o Natural Earth II (relevo natural pintado, domínio público) para Mercator, aplica sombreamento de relevo, degradê de profundidade no oceano e brilho ciano na costa. Use `python3 basemap3.py z4` (mundo) e `python3 basemap3.py d7` (detalhe da Rússia europeia).
- `render3.py`: motor de animação v3. Inclui câmera 2.5D inclinada, nuvens com ano 3D, territórios com o relevo aparecendo por baixo (sem pintar mares e lagos), rios, nomes em Cinzel, mares em ciano espaçado, medalhões de ícone, rota listrada, seta curva, anéis pulsantes, molduras metálicas de personagem, régua de anos, painel de pergaminho de área igual e vinheta HN.
  - `python3 render3.py still 12.5 40` renderiza quadros soltos.
  - `run3.sh` gera o vídeo inteiro em 4 partes paralelas e faz a mixagem com a narração.

## v1/v2 (histórico)
- `basemap.py` / `basemap2.py`: relevo cinza-azulado (AWS Terrain Tiles z4/z7 + Natural Earth).
- `render.py` / `run.sh`: motor da v2.

## Pesquisa
- `yt2.py`: coleta títulos e visualizações do YouTube (pesquisa de temas).

## Dependências
- `pip install pyshp shapely pycairo numpy pillow`, ffmpeg.
- Fonte **Cinzel** (OFL): baixe do Google Fonts e instale em `~/.fonts`.
- Os caminhos dos dados ficam no topo de cada script (variável `S`).
- `masks3.py`: gera as máscaras `landmask3.png` e `detail7_mask3.png` a partir das imagens coloridas (água = azul − vermelho > 45). Rode depois do `basemap3.py`.
