# O que falta para fechar o vídeo 01: "Como a Rússia ficou tão GRANDE?"

> **Status (09/12/2026):** narração pronta dos caps. 1, 2, 4 e 9 (créditos do mês esgotados). Caps. 1, 2, 4 e 9 já montados no motor (mapa, pinturas, miniaturas, reconstruções, trilhas e efeitos). Faltam: narração dos caps. 3, 5, 6, 7, 8 e 10 (após a renovação dos créditos em 06/01 ou um upgrade), miniatura do Kremlin de 1300, nome/licença das trilhas da Biblioteca do YouTube e o tema do próximo vídeo (cap. 10).

Vídeo completo: cerca de 23 min. Prontos: gancho (0:00–1:25) e os caps. 1, 2, 4 e 9.

Legenda:
- 🟥 **Essencial**: sem isso o vídeo não sai.
- 🟧 **Importante**: dá veracidade; se faltar, troco por animação de mapa.
- 🟩 **Opcional**: enriquece o vídeo.

Marque `[x]` no que já conseguiu. Os nomes de arquivo já estão no padrão: o número da cena vem na frente, e eu encaixo tudo automaticamente.

---

## 1. O que eu faço sozinho (você não precisa procurar nada disto)

- Todas as animações de mapa: câmera, territórios crescendo, setas de guerra, rotas, rios, cidades, régua de anos, nuvens com ano 3D.
- Painéis de mapa antigo (comparações com o Brasil), rosa dos ventos, cartuchos e escala.
- Molduras das pinturas, com crédito e movimento lento de câmera sobre o quadro.
- Fichas de personagem, citação na tela (Filoteu), árvore Rurikidas → Romanov e os quatro fatores do capítulo 9.
- Selo `RECONSTRUÇÃO POR IA`, legenda `FRONTEIRAS APROXIMADAS` e vinheta HN.
- Mixagem final em −14 LUFS, tela final e as miniaturas (thumbnails) 1 e 2 da Parte D do roteiro.

---

## 2. 🟥 Narração completa (ElevenLabs)

- [x] **Seu ok para gerar.** Feito até onde os créditos deram: caps. 1, 2, 4 e 9 (dois takes cada, pasta `narracao/`).
- [ ] Caps. 3, 5, 6, 7, 8 e 10: cerca de 9.800 caracteres, aproximadamente **20 mil créditos** com dois takes (ou 10 mil com um take). Gero assim que os créditos renovarem (06/01) ou se você fizer upgrade do plano.
- [x] Altura de Pedro I: resolvido. Na tela vai `MAIS DE 2 M`, igual ao que a narração já diz.
- [ ] Alternativa: gravar com a sua própria voz. É o mais seguro para as regras de conteúdo do YouTube. Nesse caso, mande um WAV por capítulo (`voz-00.wav` … `voz-10.wav`).

---

## 3. 🟥 Fronteiras históricas → pasta `assets/fronteiras/`

A forma mais rápida é baixar os arquivos do projeto aberto **historical-basemaps** (GitHub: `aourednik/historical-basemaps`, pasta `geojson`). Daqui eu não consigo baixar de outros repositórios. Confira a licença no repositório; o crédito vai na descrição do vídeo.

Anos de que preciso (se algum não existir, mande o mais próximo):

- [x] `world_1000.geojson`: Rus de Kiev no auge (cap. 1)
- [x] `world_1200.geojson`: principados divididos (cap. 1)
- [x] `world_1279.geojson` e `world_1300.geojson`: Horda Dourada (gancho e cap. 1)
- [x] `world_1400.geojson`: Moscou depois de Kulikovo (cap. 2)
- [x] `world_1492.geojson` e `world_1500.geojson`: Novgorod, Ugra, canatos (cap. 2)
- [x] `world_1530.geojson`: antes de Ivan, o Terrível (cap. 3)
- [x] `world_1600.geojson` e `world_1650.geojson`: Sibéria e Tempo de Dificuldades (cap. 4–5)
- [x] `world_1700.geojson` e `world_1715.geojson`: Suécia no Báltico, Pedro (cap. 6)
- [x] `world_1783.geojson` e `world_1800.geojson`: Crimeia, partilhas da Polônia (cap. 7)
- [x] `world_1815.geojson` e `world_1880.geojson`: Cáucaso, Ásia Central, Amur (cap. 8)
- [x] `world_1900.geojson` e `world_1914.geojson`: auge do império (cap. 8–9)
- [x] `world_1920.geojson`: 1917 e as independências (cap. 10)

Se não conseguir, eu desenho tudo à mão, como fiz com a Horda Dourada. Funciona, mas fica menos preciso e leva mais tempo.

---

## 4. 🟧 Pinturas e fotos de domínio público → pasta `assets/pinturas/`

Daqui eu não consigo baixar do Wikimedia Commons (a rede bloqueia), então preciso que você baixe. Pegue a **maior resolução** disponível e confira se a página diz *Public domain*.

| ✓ | Arquivo | Obra | Cena |
|---|---|---|---|
| [x] | `00-mapa-alasca-antigo.jpg` | Qualquer mapa antigo do Alasca russo (séc. XVIII–XIX) | Gancho |
| [x] | `01-batismo-kiev.jpg` | *Batismo dos kievanos*, Klavdy Lebedev (ou V. Vasnetsov) | 988 |
| [x] | `02-kremlin-kalita-vasnetsov.jpg` | *Kremlin de Moscou no tempo de Ivan Kalitá*, Apollinary Vasnetsov | 1325 |
| [x] | `02-kulikovo-yvon-1850.jpg` | *Batalha de Kulikovo*, Adolphe Yvon | 1380 |
| [x] | `02-ivan-iii-retrato.jpg` | Retrato/gravura de Ivan III | 1462–1505 |
| [x] | `02-ivan-iii-sofia.jpg` | Casamento de Ivan III e Sofia **ou** a águia bicéfala | Terceira Roma |
| [x] | `03-ivan-terrivel-vasnetsov-1897.jpg` | *Czar Ivan, o Terrível*, Viktor Vasnetsov | 1547 |
| [x] | `03-stroganov.jpg` | Retrato de um Stroganov ou ícone/gravura do comércio de peles | Stroganov |
| [x] | `03-yermak-surikov-1895.jpg` | *A conquista da Sibéria por Yermak*, Vasily Surikov | 1582 (**prioridade**) |
| [x] | `04-expulsao-poloneses-lissner-1908.jpg` | *Expulsão dos poloneses do Kremlin*, Ernest Lissner | 1612 |
| [x] | `04-mikhail-romanov.jpg` | Retrato de Mikhail Romanov | 1613 |
| [x] | `06-pedro-serov-1907.jpg` | *Pedro I*, Valentin Serov | Pedro (**prioridade**) |
| [x] | `06-poltava.jpg` | *Batalha de Poltava*, Louis Caravaque ou Ivan Nikitin | 1709 |
| [x] | `07-catarina-ii.jpg` | Retrato de Catarina II, Rokotov ou Eriksen | Catarina (**prioridade**) |
| [x] | `08-gunib-roubaud.jpg` | *Tomada de Gunib*, Franz Roubaud | Cáucaso |
| [x] | `08-portas-tamerlao-vereshchagin-1872.jpg` | *As portas de Tamerlão*, Vasily Vereshchagin | Ásia Central |
| [x] | `08-tratado-alasca-leutze-1867.jpg` | *Assinatura do tratado do Alasca*, Emanuel Leutze | 1867 |
| [x] | `10-revolucao-1917.jpg` | Foto de domínio público de Petrogrado em 1917 | 1917 |
| [x] | `10-nicolau-ii.jpg` | Foto de Nicolau II | 1917 |

As três marcadas como **prioridade** entram também no gancho. Quando chegarem, substituem os monogramas "Y", "P·I" e "C·II" das molduras.

---

## 5. 🟧 Miniaturas 3D isométricas → pasta `assets/miniaturas/`

**PNG com fundo transparente**, mínimo 1024 px, todas no mesmo estilo. Prompt-base (Midjourney / Flux / Ideogram):

> `isometric 3D miniature diorama of [LUGAR], [ÉPOCA], highly detailed, warm sunlight from top-left, soft shadow, isolated on plain background, game asset style, muted earthy colors, no text --ar 1:1`

Dica: gere todas na mesma sessão e com o mesmo *seed/style reference*, para parecerem uma coleção. Se a ferramenta não fizer fundo transparente, use fundo liso que eu recorto.

| ✓ | Arquivo | [LUGAR], [ÉPOCA] |
|---|---|---|
| [ ] | `00-02-kremlin-madeira-1300.png` | small wooden kremlin fortress on a hill by a river, Moscow, year 1300 (**usado no gancho e no cap. 2**) |
| [x] | `01-kiev-seculo-x.png` | Kiev on a hill above the Dnieper river, 10th century, wooden walls and church |
| [x] | `02-novgorod-santa-sofia.png` | medieval Novgorod with Saint Sophia cathedral, 15th century |
| [x] | `03-kazan-1552.png` | walled city of Kazan with towers, 1552 |
| [x] | `03-isker.png` | Isker, capital of the Siberian Khanate, wooden fort on a riverbank, 1582 |
| [x] | `05-ostrog-siberiano.png` | Russian wooden palisade fort (ostrog) on a Siberian river, 17th century |
| [x] | `05-iakutsk-1632.png` | Yakutsk wooden fortress, 1632, snow |
| [x] | `06-sao-petersburgo-1-pantano.png` | marshy river delta of the Neva, 1702, empty |
| [x] | `06-sao-petersburgo-2-fortaleza.png` | Peter and Paul Fortress under construction, 1703 |
| [x] | `06-sao-petersburgo-3-cidade.png` | early Saint Petersburg with canals and buildings, 1725 |
| [x] | `07-sebastopol-1783.png` | Sevastopol harbor with sailing warships, 1783 |
| [x] | `08-vladivostok-1860.png` | small Vladivostok military post on a Pacific bay, 1860 |
| [x] | `07-sitka-novo-arkhangelsk.png` | Novo-Arkhangelsk (Sitka), Russian America, wooden fort by the sea, 1800 |

---

## 6. 🟩 Reconstruções por IA → pasta `assets/reconstrucoes/`

Imagem **1920×1080 ou maior** (ou vídeo MP4 1080p de 5–8 s). Estilo: cinematográfico, luz natural, cores frias e dessaturadas. **Nada de rosto de personagem histórico real em close.** Em cada uma eu coloco o selo `RECONSTRUÇÃO POR IA`.

| ✓ | Arquivo | Cena |
|---|---|---|
| [x] | `01-cavaleiros-mongois-estepe.jpg` | Cavaleiros mongóis na estepe de inverno, fumaça no horizonte |
| [x] | `02-rio-ugra-1480.jpg` | Margem de rio congelando no outono, tropas imóveis dos dois lados |
| [x] | `03-cerco-kazan.jpg` | Muralhas de Kazan sob cerco, explosão de mina, fumaça de pólvora |
| [x] | `03-cossacos-arrastando-barcos.jpg` | Cossacos puxando barcos de madeira por terra entre pinheiros, outono |
| [x] | `05-zibelina-taiga.jpg` | Zibelina na neve; taiga infinita sob céu cinza |
| [x] | `05-povo-siberiano.jpg` | Assentamento siberiano com tendas de couro, família com roupas de pele (com respeito, sem estereótipo) |
| [x] | `06-estaleiro-holandes.jpg` | Estaleiro holandês do séc. XVII com um homem muito alto trabalhando, de costas ou de longe |
| [x] | `06-pantano-neva.jpg` | Milhares de trabalhadores drenando um pântano sob chuva |

Se alguma faltar, a cena fica só com mapa e pintura. O vídeo funciona sem elas.

---

## 7. 🟥 Trilhas e efeitos → pasta `assets/trilhas/`

Use a **Biblioteca de Áudio do YouTube** (YouTube Studio → Biblioteca de áudio), que não gera reivindicação de Content ID, ou uma biblioteca paga. **Guarde a licença** junto de cada arquivo (print ou TXT).

Músicas (instrumentais, sem voz):
- [x] `trilha-principal.mp3`: orquestral épico e contido, para o fio condutor do vídeo
- [x] `trilha-tensao.mp3`: tambores graves, para mongóis, cercos e guerras
- [x] `trilha-siberia.mp3`: ambiente frio e misterioso, para taiga e povos siberianos
- [x] `trilha-imperial.mp3`: mais grandiosa, para Pedro e Catarina
- [x] `trilha-final.mp3`: reflexiva, para os capítulos 9 e 10

Efeitos sonoros:
- [x] `sfx-whoosh.wav`: nuvens e transições
- [x] `sfx-pop.wav`: medalhões aparecendo
- [x] `sfx-tick.wav`: régua de anos
- [x] `sfx-tambores-cavalos.wav`: chegada dos mongóis
- [x] `sfx-canhao-polvora.wav`: Kazan, Poltava
- [x] `sfx-vento-neve.wav`: Sibéria e Ugra
- [x] `sfx-sino-igreja.wav`: 988 e Terceira Roma
- [x] `sfx-carimbo.wav`: anexação da Crimeia
- [x] `sfx-mar-ondas.wav`: Pacífico, Alasca, Sebastopol
- [x] `sfx-papel-rasgando.wav`: 1917

---

## 8. Decisões que só você pode tomar

- [ ] Aprovar os ~19 mil créditos da narração, ou gravar com a própria voz.
- [ ] Tema do próximo vídeo para a tela final. O roteiro sugere *"Como a União Soviética se formou e se desfez"*.
- [ ] Miniatura (thumbnail) para o teste A/B: conceitos 1 ("CABE 2 BRASIS") e 2 ("1300 → HOJE"). Eu faço as duas com o motor do canal.

---

## Mínimo para eu começar já

Com estes itens eu monto o vídeo inteiro. O resto vai sendo encaixado conforme chega:

1. Ok da narração.
2. Os arquivos de fronteiras (ou o ok para eu desenhar à mão).
3. As 3 pinturas de prioridade: Yermak, Pedro e Catarina.
4. Pelo menos a `trilha-principal` e a `trilha-tensao`, com licença.

## Como enviar

Anexe aqui no chat ou suba no branch `claude/bold-franklin-wfhbtr`, dentro de `canal-historia/01-russia/assets/` (pastas `fronteiras/`, `pinturas/`, `miniaturas/`, `reconstrucoes/`, `trilhas/`). Arquivos acima de 100 MB, só pelo chat.
