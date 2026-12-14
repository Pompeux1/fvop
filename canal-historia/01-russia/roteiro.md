# Vídeo 01 — Como a Rússia ficou tão GRANDE?

**Título principal:** Como a Rússia ficou tão GRANDE? A história do Império Russo no mapa
**Duração-alvo:** 22–24 min (cerca de 3.100 palavras de narração, a ~140 palavras/min)
**Formato:** documentário educativo em mapa animado + cenas de reconstrução + pinturas de domínio público
**Público:** brasileiros curiosos por história e geografia (estudantes, vestibulandos, quem quer aprender por prazer)

---

## Parte A — Identidade visual do canal **Histórias Narradas** (a "bíblia" de produção, v3)

Tudo abaixo vale para **todos** os vídeos do canal. A v3 adota a linguagem de "atlas pintado" que o canal escolheu como referência: mapa colorido com relevo, câmera inclinada, nomes com serifa, ícones em medalhões e transições por nuvens. A assinatura própria vem do **azul** (protagonista, rótulos e vinheta HN), dos painéis de pergaminho para comparações e da régua de anos azul-marinho. Nenhuma arte, música ou elemento gráfico da referência é copiado: tudo é gerado pelo motor do canal a partir de dados públicos.

| Elemento | Definição |
|---|---|
| **Nome / assinatura** | **HISTÓRIAS NARRADAS** · subtítulo "O MUNDO CONTADO NO MAPA" · monograma **HN** dentro de um hexágono azul |
| **Mapa-base** | Relevo natural pintado (Natural Earth II, domínio público): florestas verdes, tundra, estepe dourada, desertos ocre e cordilheiras sombreadas |
| **Oceano** | Azul-petróleo profundo com degradê de profundidade e **brilho ciano na costa** |
| **Rios e lagos** | Azul-ciano claro, ficando mais grossos no zoom |
| **Câmera** | **2.5D inclinada** (perspectiva de "mesa de guerra"), com névoa leve no horizonte e sombras de nuvens passando sobre o mapa |
| **Cor do canal / protagonista** | **Azul-royal** `#2F6EE6` com o relevo aparecendo por baixo e contorno branco fino · `#3FA9F5` / `#9BD5FF` nos destaques |
| **Paleta de potências (fixa no canal)** | Protagonista: azul-royal · Mongóis/Horda: vermelho-sangue `#A8221E` · Suécia: amarelo `#E3B341` · Polônia-Lituânia: rosa `#D0607F` · Otomanos: verde-escuro `#3E9C6B` · China (Qing): roxo `#8E5BC9` · Brasil (comparações): verde-bandeira `#2FA84F` · Riqueza/recursos: âmbar luminoso |
| **Tipografia** | **Cinzel** (serifa clássica, licença OFL) para nomes de territórios, títulos e fichas · **Inter** Bold para números e rótulos |
| **Nomes no mapa** | Cinzel branco com sombra, "deitado" no plano do mapa (inclina junto com a câmera) |
| **Mares e oceanos** | Inter em **ciano, letras espaçadas** (ex.: `M A R   N E G R O`), aparecem só na escala certa |
| **Rótulos** | Caixa azul-marinho `#0E2240` com **barra azul-celeste à esquerda** (marca do canal) |
| **Medalhões de ícone** | Círculo escuro com aro prateado e ícone ilustrado (moedas, coroa, espadas, relógio, "?", cidade, floco de neve); entram com um "salto" |
| **Rotas** | **Faixa listrada** grossa (âmbar/preto) para tributos, comércio e caminhos de exército; **seta curva grossa** com borda branca para avanços e expedições |
| **Pulsos** | Anéis concêntricos em cidades-chave (capitais, batalhas) |
| **Régua de anos** | Fileira de 7 caixas no rodapé; o ano atual fica em azul-celeste e os vizinhos em branco |
| **Personagens** | **Moldura metálica prateada** com losangos no topo e na base; retrato (ou monograma provisório), nome em Cinzel e anos. Entra deslizando pela esquerda. |
| **Viagem no tempo** | Mergulho em **nuvens** com o **ano gigante em 3D** (face gelo-azulada, laterais azul-marinho) |
| **Comparações de tamanho** | **Painel de mapa antigo**: papel envelhecido com manchas, dobras e bordas gastas; moldura com escala de graus; linhas de rumo; rosa dos ventos de 32 pontas com flor-de-lis no norte; escala gráfica em km; textos em cartuchos. Sempre sempre em **projeção de área igual** ("PROJEÇÃO DE ÁREA IGUAL · MESMA ESCALA"), nunca no Mercator |
| **Pinturas e documentos** | Na mesma moldura metálica, com crédito `AUTOR, ANO · DOMÍNIO PÚBLICO` |
| **Reconstruções** | Tela cheia, levemente esfriadas (tom azul), vinheta, selo **`RECONSTRUÇÃO POR IA`** no canto inferior esquerdo |
| **Fronteiras atuais** | As reconhecidas internacionalmente (ex.: Crimeia como Ucrânia nos mapas atuais) |
| **Ritmo** | Plano-sequência: a câmera quase nunca corta, só voa de um ponto a outro. Algo novo a cada 4–6 s |
| **Som** | Trilha baixa (−24 a −28 dB sob a voz), "whoosh" nas nuvens, "pop" nos medalhões, "tick" na régua de anos, ambiência (vento, neve, mar). Mix em −14 LUFS |
| **Vinheta** | 3 s: o hexágono se desenha, o monograma HN aparece e depois o nome do canal |

### A1. Kit de animações (para não depender só de banco de imagens)
Esses recursos são gerados pelo motor do canal (`ferramentas/render3.py` + `ferramentas/basemap3.py`) e não precisam de nenhuma imagem pronta:

1. **Mapa pintado com câmera 2.5D** e troca automática para relevo de alta resolução nos zooms próximos.
2. **Território que cresce** a partir de um ponto (conquista) ou se revela em "cortina" (de oeste para leste), sempre sem pintar mares e lagos.
3. **Transição por nuvens** com ano 3D.
4. **Painel de pergaminho** de área igual (ex.: quantos Brasis cabem).
5. **Rota listrada** e **seta curva grossa**.
6. **Medalhões de ícone** com salto.
7. **Moldura metálica** de personagem (vira retrato quando houver pintura).
8. **Régua de anos** e contador ("11 FUSOS HORÁRIOS" contando).
9. **Faixas temáticas** (fusos horários, rios, cordilheiras).
10. **Partículas e pulsos:** brilho de recursos (peles, ouro), anéis concêntricos, sombras de nuvens.

Próximos itens do kit para o vídeo completo: cartão de documento/citação com efeito de máquina de escrever, árvore dinástica (Rurikidas → Romanov), quadro de batalha (estandartes, blocos de tropas, "1 UNIDADE = 1.000"), gráfico animado de área por século e *parallax* 2.5D nas pinturas e reconstruções.

**Regra de ouro de precisão:** toda fronteira histórica é aproximada — mostrar a legenda discreta `FRONTEIRAS APROXIMADAS` sempre que um mapa histórico aparecer.

---

## Parte B — Roteiro

Legenda das marcações:
- **[MAPA]** animação no mapa · **[3D]** miniatura isométrica · **[PINTURA]** obra de domínio público · **[IA]** cena de reconstrução (marcar `RECONSTRUÇÃO POR IA`) · **[TEXTO]** número/rótulo na tela · **[SOM]** efeito ou música
- Texto em itálico depois de "NARRAÇÃO" é o que você fala.

---

### 0. GANCHO (0:00 – 1:15)

**[MAPA]** Abre atravessando nuvens até revelar o mundo inteiro, em câmera inclinada. A Rússia atual acende em azul-royal, de oeste a leste, como um rastilho de pólvora.
**[TEXTO]** `≈ 17,1 MILHÕES KM²`

NARRAÇÃO:
*Este é o maior país do planeta. Mais de dezessete milhões de quilômetros quadrados.*

**[MAPA]** O mapa vira um **painel de pergaminho** de área igual. O contorno do Brasil (verde) se descola da América do Sul e "voa" até a Rússia — **em tamanho real**, corrigido para a latitude (não é o tamanho distorcido do mapa). Cabe uma vez… e uma segunda cópia aparece ao lado.

*Pra você ter uma ideia: se a gente pegar o Brasil e colocar em cima da Rússia, ele cabe duas vezes. E ainda sobra espaço.*

**[MAPA]** Faixas verticais dos fusos horários atravessam o país; contador `1 … 11`.
**[TEXTO]** Dois relógios: `KALININGRADO 06:00` / `CHUKOTKA 16:00`

*A Rússia atravessa onze fusos horários. Quando o sol está nascendo em Kaliningrado, no extremo oeste, já são quatro da tarde na península de Chukotka, do outro lado, quase tocando o Alasca.*

**[MAPA]** A Sibéria se destaca; o Brasil (tamanho real) aparece dentro dela, com folga.

*Só a Sibéria, sozinha, é maior que o Brasil inteiro.*

**[SOM]** Corte seco. Silêncio de 1 s.
**[MAPA]** Tudo apaga. Mergulho nas nuvens com o ano **1300** em 3D; ao sair delas, zoom forte até um pontinho no meio da floresta. Régua de anos: `1300`.
**[3D]** Uma pequena fortaleza de madeira à beira de um rio: Moscou.

*Mas, há setecentos anos, nada disso existia. Em 1300, Moscou era só um principado pequeno, cercado de floresta, que caberia várias vezes dentro de Minas Gerais. E mais: Moscou nem era livre. Ela pagava tributo aos herdeiros do maior império de terras contínuas da história: os mongóis.*

**[MAPA]** Uma mancha vermelho-escura (Horda Dourada) cobre toda a região ao redor de Moscou.

*Então como é que esse pedacinho de floresta virou o maior país da Terra?*

**[PINTURA]** Sequência rápida de 4 cartões (1,5 s cada): Yermak (Surikov), Pedro, o Grande (Serov), Catarina II, mapa do Alasca.

*A resposta passa por peles de animais que valiam mais que ouro, por um bando de cossacos que atravessou montanhas para enfrentar um canato inteiro, por um czar que construiu uma capital em cima de um pântano, e por uma imperatriz que anexou a Crimeia com uma simples proclamação.*

*Hoje a gente vai contar essa história do começo. No mapa.*

**[SOM]** Vinheta do canal Histórias Narradas (3 s).

---

### 1. RUS DE KIEV E A CHEGADA DOS MONGÓIS (1:15 – 3:30)

**[MAPA]** Régua de anos: `862`. Europa Oriental. Linhas azuis dos rios Dnieper e Volkhov se desenham de norte a sul; setas de barcos descendo do Báltico ao Mar Negro.
**[TEXTO]** `ROTA DOS VARANGIANOS AOS GREGOS`

NARRAÇÃO:
*Pra entender a Rússia, a gente precisa começar num lugar que hoje nem fica na Rússia: Kiev.*

*No século nove, esta região era cortada por rios enormes, e esses rios eram estradas. Por eles passavam comerciantes escandinavos — os varangianos — levando peles, mel, cera e escravizados do Báltico até Constantinopla, a cidade mais rica da Europa.*

**[3D]** Kiev no alto de uma colina sobre o Dnieper.
**[MAPA]** A Rus de Kiev se preenche (cor neutra cinza-claro, não azul-royal — ainda não é a "Rússia").

*Ao longo dessa rota surgiu uma federação de cidades governadas por uma mesma família de príncipes, a dinastia Rurikida. Os historiadores chamam esse conjunto de Rus de Kiev. É dela que vêm os nomes "Rússia", "russo" — e também a origem comum de russos, ucranianos e bielorrussos.*

**[PINTURA]** Batismo de Vladimir / Batismo de Kiev (ver lista de obras).
**[TEXTO]** `988 · CRISTIANIZAÇÃO`

*Em 988, o príncipe Vladimir se converteu ao cristianismo ortodoxo, a fé de Constantinopla. Essa escolha vai acompanhar a Rússia por mil anos: alfabeto, arte, arquitetura, a ideia de quem é "dos nossos" e quem é "de fora".*

**[MAPA]** A Rus se fragmenta em manchas menores (principados), com rótulos: `KIEV`, `NOVGOROD`, `VLADIMIR`, `RIAZAN`… Moscou aparece pela primeira vez como um ponto discreto.
**[TEXTO]** `1147 · PRIMEIRA MENÇÃO A MOSCOU`

*Só que a Rus nunca foi um país unificado como a gente imagina hoje. Com o tempo, ela se dividiu em dezenas de principados rivais. Lá no meio da floresta, em 1147, aparece pela primeira vez nos registros uma vila sem importância nenhuma: Moscou.*

**[SOM]** Tambores distantes, cavalos.
**[MAPA]** Régua de anos `1237`. Setas vermelho-escuras entram pelo leste, rápidas, em várias pontas. Cidades piscam e "apagam" uma a uma: `RIAZAN`, `VLADIMIR`, `MOSCOU`, `KIEV (1240)`.
**[IA]** Cavaleiros mongóis na estepe de inverno, horizonte coberto de fumaça.

*E aí, em 1237, chegou o desastre. Os mongóis — netos de Gengis Khan — entraram pelo leste com uma velocidade que ninguém na Europa conseguia acompanhar. Em três anos, quase todos os principados da Rus foram arrasados. Em 1240, Kiev, a cidade mais importante da região, foi saqueada.*

**[MAPA]** Surge a Horda Dourada (vermelho-escuro) cobrindo a estepe do Danúbio à Sibéria Ocidental. Os principados russos ficam com contorno vermelho tracejado = "dependentes".
**[TEXTO]** `HORDA DOURADA` · rótulo pequeno: `CAPITAL: SARAI`

*Os mongóis não ocuparam as florestas do norte. Eles fizeram algo mais esperto: deixaram os príncipes russos no poder, desde que pagassem tributo e obedecessem. Cada príncipe precisava viajar até a capital da Horda, Sarai, e receber do khan uma licença para governar.*

*Esse período durou uns duzentos e quarenta anos. Os russos chamam de "jugo tártaro-mongol". E é exatamente aqui que Moscou vai encontrar a sua oportunidade.*

---

### 2. MOSCOU: DE COBRADORA DE IMPOSTOS A "TERCEIRA ROMA" (3:30 – 6:30)

**[MAPA]** Zoom em Moscou. Régua de anos `1325`.
**[3D]** Kremlin de madeira sobre a colina, rio Moscou ao redor.
**[PINTURA]** "Kremlin de Moscou no tempo de Ivan Kalitá" — Apollinary Vasnetsov.

NARRAÇÃO:
*No começo do século quatorze, o príncipe de Moscou se chamava Ivan, e tinha um apelido curioso: Kalitá — "bolsa de dinheiro".*

*Ivan descobriu que a melhor forma de crescer não era enfrentar os mongóis, e sim trabalhar para eles. Ele conseguiu do khan o direito de recolher o tributo dos outros principados russos. Moscou virou a cobradora oficial da Horda.*

**[MAPA]** Setas finas de "moedas" (pontos âmbar) saem de vários principados e convergem para Moscou; uma parte segue para Sarai.

*Parte desse dinheiro ia pra Horda. Parte ficava em Moscou. E com ele, Ivan comprava terras, comprava aliados e casava os filhos com as famílias certas.*

**[TEXTO]** `1325 · O LÍDER DA IGREJA RUSSA SE MUDA PARA MOSCOU`

*Ele também conseguiu atrair para Moscou o chefe da Igreja russa, o metropolita. Ou seja: em poucas décadas, Moscou passou a concentrar dinheiro e prestígio religioso. As duas coisas que faltavam pra uma cidade pequena se tornar uma capital.*

**[MAPA]** O território de Moscou passa para a cor **azul-royal** pela primeira vez e cresce em pequenas "mordidas" sobre os vizinhos (anima 1325 → 1380).

*A partir daqui, a cor azul no mapa é Moscou. E repara como ela vai crescendo, pedaço por pedaço.*

**[PINTURA]** "Batalha de Kulikovo" — Adolphe Yvon (1850).
**[MAPA]** Régua de anos `1380`. Marcador de batalha (dois sabres cruzados) ao sul de Moscou: `KULIKOVO`.

*Em 1380, o neto de Ivan, Dmitri, fez o que ninguém tinha feito: enfrentou um exército da Horda em campo aberto, na batalha de Kulikovo, e venceu. A vitória não acabou com o domínio mongol — dois anos depois, os mongóis voltaram e incendiaram Moscou. Mas a ideia ficou: Moscou era quem liderava os russos contra a Horda.*

**[MAPA]** A Horda Dourada se rachando em pedaços: `CANATO DE KAZAN`, `CANATO DE ASTRACÃ`, `CANATO DA CRIMEIA`, `GRANDE HORDA`, `CANATO DA SIBÉRIA`.

*E a Horda começou a enfraquecer por dentro. Brigas de sucessão, peste, rebeliões. No século quinze, aquele império gigante já tinha se partido em vários canatos menores.*

**[PINTURA]** Retrato de Ivan III (gravura de domínio público).
**[MAPA]** Régua de anos `1462 → 1505`, contagem rápida. Moscou engole Novgorod (enorme território no norte, até o Ártico) — `NOVGOROD · 1478`.

*Quem aproveitou isso foi Ivan III, chamado de "o Grande". Em 1478 ele conquistou Novgorod, uma república comerciante riquíssima que controlava uma faixa imensa de terra até o Oceano Ártico. De uma vez, o território de Moscou deu um salto.*

**[MAPA]** Rio Ugra destacado. Dois exércitos (azul-royal e vermelho-escuro) frente a frente, um de cada lado do rio. Neve caindo. Régua de anos `1480`.
**[IA]** Margem de rio congelando no outono, tropas em silêncio dos dois lados.

*E em 1480 aconteceu um dos momentos mais estranhos da história russa. O khan da Grande Horda marchou contra Moscou para cobrar o tributo atrasado. Os dois exércitos se encontraram no rio Ugra… e ficaram parados. Semanas olhando um para o outro, de margens opostas. Até que, com o inverno chegando, os mongóis simplesmente foram embora.*

*Sem uma grande batalha, o jugo mongol terminou. Os russos chamam esse episódio de "a Grande Parada no Ugra".*

**[PINTURA]** Casamento de Ivan III com Sofia Paleóloga / símbolo da águia bicéfala.
**[TEXTO]** `1453 · QUEDA DE CONSTANTINOPLA`
**[MAPA]** Zoom out: Constantinopla cai (verde otomano). Linha conectando Roma → Constantinopla → Moscou.

*Tem mais um detalhe importante. Em 1453, Constantinopla, o centro do mundo ortodoxo, tinha caído nas mãos dos otomanos. Ivan III se casou com Sofia, sobrinha do último imperador bizantino, e adotou o símbolo de Bizâncio: a águia de duas cabeças.*

**[TEXTO]** Citação na tela: `"DUAS ROMAS CAÍRAM, A TERCEIRA ESTÁ DE PÉ, E UMA QUARTA NÃO HAVERÁ."` — monge Filoteu, c. 1520

*Pouco depois, um monge resumiu a nova visão de mundo numa frase famosa: duas Romas caíram, a terceira está de pé, e uma quarta não haverá. A terceira Roma era Moscou. A partir daqui, Moscou não se via mais como um principado. Se via como herdeira de um império.*

---

### 3. IVAN, O TERRÍVEL: O CAMINHO PARA O LESTE SE ABRE (6:30 – 9:30)

**[PINTURA]** "Czar Ivan, o Terrível" — Viktor Vasnetsov (1897).
**[TEXTO]** `1547 · PRIMEIRO "CZAR" COROADO`

NARRAÇÃO:
*Em 1547, o neto de Ivan III, também chamado Ivan, foi coroado com um título novo: czar. A palavra vem de "César". Ele entrou para a história como Ivan, o Terrível — e esse apelido não é à toa. Mas, para a nossa história, o que importa é o que ele fez no mapa.*

**[MAPA]** Visão do rio Volga inteiro, de norte a sul, desenhado em azul brilhante. `CANATO DE KAZAN` e `CANATO DE ASTRACÃ` bloqueando o rio.

*Olha esse rio. É o Volga, o maior rio da Europa. Ele desce do coração da Rússia até o Mar Cáspio. Quem controlasse o Volga controlaria o comércio com a Pérsia e a Ásia Central. E, no meio do caminho, havia dois herdeiros da Horda: os canatos de Kazan e de Astracã.*

**[3D]** Kazan murada, com torres.
**[MAPA]** Régua de anos `1552`. Setas azul-royal descem o Volga; cerco a Kazan (anel pulsante). Kazan vira azul-royal.
**[IA]** Muralhas de Kazan sob cerco, fumaça de pólvora.

*Em 1552, depois de um cerco longo, com minas de pólvora explodindo as muralhas, Kazan caiu. Quatro anos depois, em 1556, foi a vez de Astracã.*

**[MAPA]** O Volga inteiro fica azul-royal até o Cáspio. Destaque: a "porta" dos Montes Urais se abre (brilho na cordilheira).

*Pela primeira vez, Moscou controlava o Volga de ponta a ponta. E, mais importante: o caminho para o leste estava aberto. Do outro lado daqueles montes — os Urais — começava a Sibéria.*

**[TEXTO]** `MONTES URAIS · FRONTEIRA ENTRE EUROPA E ÁSIA`

*Os Urais são a fronteira tradicional entre a Europa e a Ásia. E do lado de lá não havia um império organizado. Havia florestas sem fim, rios gigantescos e o que restava de mais um pedaço da Horda: o Canato da Sibéria.*

**[PINTURA]** Retrato dos Stroganov (ou ícone do comércio de sal e peles).
**[MAPA]** Marcador nas terras dos Stroganov, perto dos Urais.

*Quem deu o primeiro passo não foi o czar. Foi uma família de comerciantes muito rica, os Stroganov, donos de minas de sal e de um comércio de peles enorme na borda dos Urais. Eles queriam proteger suas terras dos ataques siberianos — e, claro, chegar às peles do outro lado.*

**[PINTURA]** "A conquista da Sibéria por Yermak" — Vasily Surikov (1895). Zoom lento pelo quadro.

*Para isso contrataram um bando de cossacos liderados por um homem chamado Yermak.*

**[TEXTO]** Cartão explicativo: `COSSACOS = comunidades de guerreiros livres da fronteira, muitos deles camponeses fugidos`

*Vale uma pausa pra explicar quem eram os cossacos. Eram comunidades de homens livres que viviam nas fronteiras — muitos eram camponeses fugidos, aventureiros, ex-soldados. Viviam de pesca, saque e de servir como mercenários. E viajavam muito bem por rio.*

**[MAPA]** Régua de anos `1581–1582`. Linha pontilhada azul-royal: barcos sobem os rios, cruzam os Urais por um trecho de arrasto (ícone de barco sendo puxado por terra) e descem o rio Tobol até `ISKER`.
**[IA]** Cossacos puxando barcos de madeira por terra, entre pinheiros, no outono.

*Com algumas centenas de homens, Yermak subiu os rios, arrastou os barcos por terra para atravessar os Urais, e desceu pelo outro lado. Em 1582, eles derrotaram as tropas do khan Kuchum e tomaram a capital do Canato da Sibéria.*

*Algumas centenas de homens. Contra um canato inteiro. A vantagem decisiva foi a pólvora: os cossacos tinham arcabuzes, e muitos dos adversários lutavam com arco e flecha.*

**[MAPA]** O Canato da Sibéria vira azul-royal. A câmera abre para mostrar o quanto ainda falta até o Pacífico — um vazio enorme.
**[TEXTO]** `ATÉ O PACÍFICO: ~ 5.000 KM`

*Yermak morreria pouco depois, afogado num rio durante uma emboscada. Mas a porta estava aberta. E do outro lado dela havia milhares de quilômetros de floresta… e uma riqueza que ia mover tudo.*

---

### 4. O TEMPO DE DIFICULDADES (9:30 – 10:30)

**[MAPA]** Zoom de volta para Moscou. Céu escurece. Régua de anos `1598`.

NARRAÇÃO:
*Antes de seguir pra Sibéria, uma parada rápida — porque o próprio Estado russo quase deixou de existir.*

*Em 1598 a dinastia de Ivan acabou sem herdeiros. Veio uma fome terrível, impostores dizendo ser filhos do czar, guerra civil… e invasões estrangeiras.*

**[MAPA]** Setas rosa (Polônia-Lituânia) entram até Moscou; setas azuis (Suécia) tomam Novgorod. `1610 · POLONESES NO KREMLIN`.
**[PINTURA]** "Expulsão dos poloneses do Kremlin, 1612" — Ernest Lissner (1908).

*Em 1610, tropas polonesas ocuparam o Kremlin. Foi preciso um levante popular, organizado por um comerciante, Kuzma Minin, e um príncipe, Dmitri Pozharsky, pra expulsar os invasores em 1612.*

**[TEXTO]** `1613 · MIKHAIL ROMANOV`

*Em 1613, uma assembleia escolheu um novo czar, de dezesseis anos: Mikhail Romanov. A família Romanov governaria a Rússia pelos trezentos anos seguintes.*

*E o mais impressionante: mesmo no meio desse caos, a expansão pela Sibéria nunca parou.*

---

### 5. A CORRIDA PELA SIBÉRIA ATÉ O PACÍFICO (10:30 – 13:45)

**[IA]** Zibelina (marta) na neve; floresta de taiga infinita sob o céu cinza.
**[TEXTO]** `ZIBELINA · "OURO MACIO"`

NARRAÇÃO:
*O motor dessa expansão tem nome: pele. Principalmente a pele da zibelina, um pequeno animal da taiga. Na Europa e na Ásia, peles de zibelina eram artigo de luxo, usadas por reis e nobres. Os russos chamavam de "ouro macio". Por um bom tempo, o comércio de peles foi uma das maiores fontes de renda do Estado russo.*

**[MAPA]** Os grandes rios siberianos se desenham em azul: `OB`, `IENISSEI`, `LENA`, `AMUR`. Pequenos trechos entre eles brilham: "arrastos".

*E a geografia ajudou. A Sibéria é cortada por rios enormes, que correm de sul para norte. Mas os afluentes desses rios quase se encostam uns nos outros. Bastava subir um rio, arrastar o barco por alguns quilômetros de terra, e descer pelo próximo. A Sibéria inteira era uma escada de rios.*

**[MAPA]** Animação acelerada com régua de anos contando `1587 → 1639`. A cada fundação, um **[3D]** forte de madeira (ostrog) "cai" no mapa e o território azul-royal se espalha a partir dele:
`TOBOLSK 1587` · `TOMSK 1604` · `IENISSEISK 1619` · `IAKUTSK 1632` · `MAR DE OKHOTSK 1639`

*O método era sempre o mesmo. Cossacos e caçadores avançavam pelos rios e construíam um ostrog — um forte de paliçada de madeira. Dali, cobravam dos povos locais um tributo em peles, chamado iasak. Quando a zibelina da região começava a acabar, eles seguiam para o próximo rio.*

**[SOM]** O "tick" da régua de anos acelera.

*Tobolsk, Tomsk, Ieniseisk, Iakutsk… E em 1639, um grupo de cossacos liderado por Ivan Moskvitin chegou ao Oceano Pacífico.*

**[TEXTO]** `1582 → 1639: ~57 ANOS`
**[MAPA]** Linha de régua: Urais → Pacífico, com o Brasil (tamanho real) ao lado para comparação.

*Pensa nisso: entre Yermak cruzar os Urais e os russos verem o Pacífico se passaram uns cinquenta e sete anos. E a distância percorrida é maior do que a largura inteira do Brasil, do litoral do Nordeste até a fronteira com o Peru. Feita de barco, a pé e de trenó.*

**[IA]** Assentamento indígena siberiano (iurtas/tendas de couro) na neve; família em roupas de pele.
**[MAPA]** Pontos com nomes de povos: `KHANTY`, `MANSI`, `EVENKS`, `SAKHA (IAKUTOS)`, `BURIATES`, `CHUKCHIS`.

*Mas é importante dizer: a Sibéria não estava vazia. Ela era habitada por dezenas de povos — khanty, mansi, evenks, sakha, buriates, chukchis e muitos outros. Muitos resistiram durante décadas; os chukchis, no extremo nordeste, nunca foram totalmente dominados pelas armas. A conquista trouxe tributo forçado, violência e, principalmente, doenças como a varíola, que devastaram populações inteiras — algo muito parecido com o que aconteceu com os povos indígenas aqui nas Américas.*

**[MAPA]** O avanço chega ao rio Amur, no sul; aparece a China (mostarda). Setas se chocam. Régua de anos `1689`.
**[TEXTO]** `TRATADO DE NERCHINSK · 1689`

*O avanço só parou quando os russos esbarraram em alguém do mesmo tamanho: a China da dinastia Qing. Depois de vários confrontos no rio Amur, os dois impérios assinaram em 1689 o Tratado de Nerchinsk — o primeiro tratado da história entre a China e uma potência europeia. A Rússia recuou do Amur. Por enquanto.*

**[MAPA]** Zoom out geral. Régua de anos `1689`. A Rússia agora vai dos Urais ao Pacífico.

*No fim do século dezessete, a Rússia já ia da Europa até o Pacífico. Mas ela ainda tinha um problema enorme: no oeste, ela continuava presa. Sem um porto decente para a Europa. E é aí que entra o czar mais famoso da história russa.*

---

### 6. PEDRO, O GRANDE: UMA JANELA PARA A EUROPA (13:45 – 16:30)

**[MAPA]** Régua de anos `1654`. Rápido: a margem esquerda do Dnieper (Hetmanato cossaco) passa a cor azul-royal com contorno tracejado. `1654 · HETMANATO COSSACO SOB PROTEÇÃO DO CZAR`.

NARRAÇÃO:
*Antes dele, em 1654, os cossacos da Ucrânia, em guerra contra a Polônia, aceitaram a proteção do czar. Pouco depois, a própria Kiev — aquela cidade onde tudo começou — passou para o controle russo, o que foi confirmado num tratado com a Polônia em 1686. Esse episódio é interpretado de formas muito diferentes por russos e ucranianos até hoje.*

**[PINTURA]** "Pedro I" — Valentin Serov (1907): Pedro caminhando contra o vento.
**[TEXTO]** `PEDRO I · MAIS DE 2 M DE ALTURA`

*Pedro chegou ao poder ainda menino e governou sozinho a partir de 1696. Era um gigante — passava dos dois metros de altura — e tinha uma obsessão: transformar a Rússia numa potência moderna, à maneira europeia.*

**[MAPA]** Zoom no litoral. Ícones de porto: `ARKHANGELSK` (gelo, congelado metade do ano) e o Mar Negro bloqueado pelos otomanos. O Báltico, controlado pela Suécia (azul).

*Olha o problema. O único porto russo para a Europa ficava em Arkhangelsk, no Ártico, congelado boa parte do ano. O Mar Negro estava nas mãos dos otomanos. E o Báltico era praticamente um lago sueco.*

**[IA]** Pedro trabalhando disfarçado num estaleiro holandês.
**[TEXTO]** `1697–1698 · A "GRANDE EMBAIXADA"`

*Pedro viajou pela Europa em pessoa, meio disfarçado, e chegou a trabalhar num estaleiro na Holanda para aprender a construir navios. Voltou com engenheiros, ideias e uma meta: tirar o Báltico da Suécia.*

**[MAPA]** Régua de anos `1700`. Grande Guerra do Norte: setas amarelas (Suécia) esmagam as azuis em `NARVA 1700`. Depois `POLTAVA 1709` — inversão, setas azul-royal esmagam as azuis.
**[PINTURA]** "Batalha de Poltava" — Louis Caravaque ou Ivan Nikitin (cartão).

*A guerra começou com um desastre: em 1700, em Narva, um exército sueco muito menor destroçou o russo. Mas Pedro reconstruiu o exército do zero. E em 1709, em Poltava, esmagou o exército do rei Carlos XII da Suécia. Foi o fim da Suécia como grande potência.*

**[3D]** São Petersburgo surgindo: primeiro o pântano, depois a fortaleza de Pedro e Paulo, depois canais e prédios.
**[IA]** Milhares de trabalhadores drenando um pântano sob chuva.

*Enquanto a guerra ainda acontecia, em 1703, Pedro fundou uma cidade nova, num terreno pantanoso tomado dos suecos, na foz do rio Neva: São Petersburgo. Foi construída por dezenas de milhares de trabalhadores forçados — muitos morreram no processo. Pedro fez dela a nova capital. Era a sua "janela para a Europa".*

**[MAPA]** Régua de anos `1721`. Litoral báltico (Estônia, Livônia) vira azul-royal. Título na tela: `IMPÉRIO RUSSO`.
**[TEXTO]** `1721 · TRATADO DE NYSTAD · PEDRO SE PROCLAMA IMPERADOR`

*Em 1721, a paz com a Suécia confirmou as conquistas no Báltico. E Pedro trocou o título: não era mais só czar. Era imperador. A partir daqui, a Rússia passa a se chamar oficialmente Império Russo.*

---

### 7. CATARINA, A GRANDE: O MAR NEGRO E A POLÔNIA (16:30 – 18:45)

**[PINTURA]** Retrato de Catarina II (Fyodor Rokotov ou Vigilius Eriksen).

NARRAÇÃO:
*Quarenta anos depois, quem assume o trono é uma mulher que nem russa era. Sofia de Anhalt-Zerbst, uma princesa alemã, que chegou ao poder em 1762 num golpe contra o próprio marido. Ela adotou o nome Catarina e governou por trinta e quatro anos. A história a chama de Catarina, a Grande.*

**[MAPA]** Sul: estepe do Mar Negro, `CANATO DA CRIMEIA` (protegido otomano, verde-claro). Setas de guerras russo-turcas. Régua de anos `1768 → 1774`.

*O objetivo de Catarina era o mesmo que Pedro não conseguiu: o Mar Negro. Ela enfrentou os otomanos em duas guerras longas. Depois da primeira, em 1774, o Canato da Crimeia deixou de ser protegido otomano.*

**[MAPA]** Régua de anos `1783`. A Crimeia passa para azul-royal com um "carimbo".
**[3D]** Porto de Sebastopol com navios.

*E em 1783, Catarina simplesmente anexou a Crimeia por decreto. Logo depois, os russos fundaram Sebastopol, que viraria a base da frota russa no Mar Negro.*

**[MAPA]** Polônia-Lituânia (rosa) grande no centro da Europa. Três "mordidas" animadas com régua de anos: `1772`, `1793`, `1795`, cada uma dividida entre Rússia (azul-royal), Prússia (cinza-azulado) e Áustria (branco-amarelado). No fim, a Polônia some.
**[TEXTO]** `PARTILHAS DA POLÔNIA`

*No oeste, ela fez algo ainda mais radical. A Polônia-Lituânia, que dois séculos antes tinha ocupado o Kremlin, estava fraca e dividida. Rússia, Prússia e Áustria resolveram repartir o país entre si. Em três partilhas — 1772, 1793 e 1795 — a Polônia desapareceu do mapa. A maior fatia ficou com a Rússia.*

**[MAPA]** Do outro lado do mundo: zoom no Alasca. Régua de anos `1784`. `KODIAK`, depois `NOVO-ARKHANGELSK (SITKA)`.

*E no outro extremo, os caçadores de peles russos já tinham atravessado o estreito de Bering. Em 1784, fundaram o primeiro assentamento permanente no Alasca. A Rússia agora tinha um pé na América do Norte.*

**[TEXTO]** `GANCHO: ...MAS ELA NÃO FICARIA LÁ POR MUITO TEMPO`

---

### 8. O SÉCULO XIX: CÁUCASO, ÁSIA CENTRAL E… A VENDA DO ALASCA (18:45 – 21:15)

**[MAPA]** Régua de anos `1800 → 1900` (contador lento). Cada aquisição acende com rótulo e ano:
`GEÓRGIA 1801` · `FINLÂNDIA 1809` · `BESSARÁBIA 1812`

NARRAÇÃO:
*No século dezenove, a expansão continua em várias frentes ao mesmo tempo. A Geórgia, em 1801. A Finlândia, tomada da Suécia, em 1809. A Bessarábia, a atual Moldávia, em 1812 — o mesmo ano em que Napoleão invadiu a Rússia e perdeu quase todo o seu exército no inverno.*

**[PINTURA]** Franz Roubaud — cena do Cáucaso (ex.: "Tomada de Gunib", c. 1886).
**[MAPA]** Montanhas do Cáucaso em relevo forte; setas que avançam e recuam várias vezes.

*No Cáucaso, a conquista foi longa e sangrenta. Os povos das montanhas — chechenos, daguestaneses, circassianos — resistiram por décadas. A guerra só terminou na década de 1860, e muitos circassianos foram expulsos para o Império Otomano.*

**[MAPA]** Ásia Central: desertos e oásis. Cartões e setas: `TASHKENT 1865` · `BUKHARA 1868` · `KHIVA 1873` · `KOKAND 1876` · `MERV 1884`.
**[PINTURA]** Vasily Vereshchagin — "As portas de Tamerlão" (1872).
**[TEXTO]** `"O GRANDE JOGO"` — Rússia (azul-royal) vs Império Britânico (vermelho-tijolo, na Índia).

*Na Ásia Central, os russos avançaram sobre as antigas cidades da Rota da Seda — Tashkent, Bukhara, Khiva, Samarcanda. Do outro lado, os britânicos, que controlavam a Índia, assistiam preocupados. Essa disputa entre os dois impérios ficou conhecida como "o Grande Jogo".*

**[MAPA]** Extremo Oriente: o Amur de novo. Régua de anos `1858 / 1860`. China (mostarda) cede a margem norte do Amur e a costa do Pacífico. **[3D]** Vladivostok.
**[TEXTO]** `VLADIVOSTOK = "SENHORA DO ORIENTE"`

*E lembra do Amur, de onde os russos tinham sido barrados em 1689? Em 1858 e 1860, com a China enfraquecida pelas Guerras do Ópio, a Rússia conseguiu tudo de volta e mais um pouco. Ali fundou uma cidade com um nome que diz tudo: Vladivostok, "a senhora do Oriente".*

**[MAPA]** Alasca pisca. Régua de anos `1867`. O Alasca muda de azul-royal para cinza-azulado (EUA).
**[PINTURA]** "A assinatura do tratado do Alasca" — Emanuel Leutze (1867).
**[TEXTO]** `1867 · US$ 7,2 MILHÕES`

*E o Alasca? Era longe demais, difícil de defender, e a zibelina e as lontras marinhas estavam acabando. Depois de perder a Guerra da Crimeia para britânicos e franceses, o governo russo temia perder o Alasca sem receber nada. Em 1867, vendeu o território aos Estados Unidos por sete milhões e duzentos mil dólares. Hoje parece uma barganha absurda — mas, na época, muitos americanos acharam que era dinheiro jogado fora.*

**[MAPA]** Régua de anos `1900`. O Império Russo no auge acende inteiro, contorno pulsando.
**[TEXTO]** `≈ 22 MILHÕES KM²` / faixa: `≈ 1/6 DAS TERRAS DO PLANETA`

*No começo do século vinte, o Império Russo tinha cerca de vinte e dois milhões de quilômetros quadrados — algo como um sexto de toda a terra firme do planeta.*

---

### 9. POR QUE DEU CERTO? (21:15 – 22:45)

**[MAPA]** Visão geral do império com 4 ícones que aparecem um a um, cada um destacando a região no mapa.

NARRAÇÃO:
*Então, recapitulando: como a Rússia ficou tão grande? Os historiadores costumam apontar alguns fatores.*

**[TEXTO]** `1 · GEOGRAFIA ABERTA`
*Primeiro, a geografia. Do oeste da Europa até a Mongólia existe uma planície imensa, quase sem barreiras naturais. Isso facilitava avançar — e também fazia os russos se sentirem sempre vulneráveis a invasões. Para muitos governantes russos, crescer era uma forma de se proteger.*

**[TEXTO]** `2 · OS RIOS`
*Segundo, os rios. A Sibéria era uma rede de estradas de água, e quem dominava os rios dominava o território.*

**[TEXTO]** `3 · AS PELES`
*Terceiro, o dinheiro. O ouro macio das peles financiou a corrida para o leste.*

**[TEXTO]** `4 · UM ESTADO CENTRALIZADO`
*E quarto, um Estado muito centralizado, que herdou dos mongóis a ideia de cobrar tributo de povos conquistados, e que conseguia mobilizar soldados e trabalhadores numa escala enorme — muitas vezes à força.*

**[MAPA]** Os povos e regiões conquistados piscam um a um (Sibéria, Cáucaso, Ásia Central, Polônia, Finlândia).

*E é bom lembrar do outro lado dessa história: cada pedaço desse mapa era casa de alguém. Siberianos, povos do Cáucaso, poloneses, finlandeses, cazaques, uzbeques. O Império Russo era um império de dezenas de povos e línguas, e muitos deles nunca escolheram fazer parte dele.*

---

### 10. FECHAMENTO (22:45 – 23:45)

**[MAPA]** Régua de anos `1917`. O mapa treme; o azul-royal se rasga em várias cores (Finlândia, Polônia, Bálticos se separam). Depois, do caos, surge uma cor vermelha nova.
**[PINTURA/FOTO]** Foto de domínio público da Revolução de 1917 (cartão).

NARRAÇÃO:
*Em 1917, no meio da Primeira Guerra Mundial, o Império Russo desmoronou. O último czar, Nicolau II, foi derrubado. Finlândia, Polônia e os países bálticos se tornaram independentes. Mas, poucos anos depois, quase todo o resto foi reunido de novo, sob uma bandeira nova, vermelha: a União Soviética.*

**[MAPA]** Fade para a Rússia atual em azul-royal; Moscou c. 1300 pisca em dourado.

*E é por isso que, quando você olha o mapa hoje, vê esse país gigantesco, do Báltico ao Pacífico. Ele é o resultado de mais de quinhentos anos de expansão — começando por um principado pequeno que pagava impostos aos mongóis.*

**[TEXTO]** Tela final (cerca de 20 s, com espaço livre no meio para os elementos de tela final do YouTube): "OBRIGADO POR ASSISTIR", "QUAL IMPÉRIO VOCÊ QUER VER NO MAPA?", "INSCREVA-SE". Sem prometer tema do próximo vídeo.

*Se você curtiu essa história, se inscreve no canal e deixa nos comentários qual império você quer ver no mapa no próximo vídeo. Até a próxima.*

---

## Parte C — Lista de materiais para produção

### C1. Pinturas e imagens (domínio público — conferir o status de cada uma no Wikimedia Commons antes de usar)
| Cena | Obra | Autor | Ano |
|---|---|---|---|
| 1 | Batismo dos kievanos | Klavdy Lebedev / Viktor Vasnetsov | séc. XIX |
| 2 | Kremlin de Moscou no tempo de Ivan Kalitá | Apollinary Vasnetsov | 1921 |
| 2 | Batalha de Kulikovo | Adolphe Yvon | 1850 |
| 2 | Ivan III rasga a carta do khan (lenda — dizer que é lenda se usar) | Aleksey Kivshenko / Nikolai Shustov | séc. XIX |
| 3 | Czar Ivan, o Terrível | Viktor Vasnetsov | 1897 |
| 3 | A conquista da Sibéria por Yermak | Vasily Surikov | 1895 |
| 4 | Expulsão dos poloneses do Kremlin | Ernest Lissner | 1908 |
| 6 | Pedro I | Valentin Serov | 1907 |
| 6 | Batalha de Poltava | Louis Caravaque | 1717–1719 |
| 7 | Retrato de Catarina II | Fyodor Rokotov / Vigilius Eriksen | séc. XVIII |
| 8 | Tomada de Gunib | Franz Roubaud | c. 1886 |
| 8 | As portas de Tamerlão | Vasily Vereshchagin | 1872 |
| 8 | Assinatura do tratado do Alasca | Emanuel Leutze | 1867 |
| Gancho/geral | Bogatyrs | Viktor Vasnetsov | 1898 |

**Evitar:** "Ivan, o Terrível e seu filho" (Repin) — muito violenta para a miniatura e o começo do vídeo.

### C2. Miniaturas 3D isométricas (prompts para gerar ou modelar)
Prompt-base (Midjourney / Flux / Ideogram):
> `isometric 3D miniature diorama of [LUGAR], [ÉPOCA], highly detailed, warm sunlight from top-left, soft shadow, isolated on transparent / plain dark background, game asset style, muted earthy colors, no text --ar 1:1`

Lugares: Kiev séc. X (colina sobre o rio) · Kremlin de madeira de Moscou c. 1300 · Novgorod (catedral de Santa Sofia) · Kazan murada 1552 · Isker (capital siberiana) · ostrog siberiano de paliçada · Iakutsk 1632 · São Petersburgo 1703 (fortaleza de Pedro e Paulo) · Sebastopol 1783 · Vladivostok 1860 · Novo-Arkhangelsk (Sitka).

### C3. Cenas de reconstrução por IA (sempre com o selo `RECONSTRUÇÃO POR IA`)
- Cavaleiros mongóis na estepe de inverno, fumaça no horizonte
- Margem do rio Ugra congelando, tropas imóveis dos dois lados
- Cerco a Kazan, explosão de mina sob a muralha
- Cossacos arrastando barcos por terra entre pinheiros
- Zibelina na neve; taiga infinita
- Ostrog de madeira à beira de um rio siberiano
- Assentamento de povo siberiano com tendas de couro
- Pedro num estaleiro holandês
- Trabalhadores drenando o pântano do Neva

Estilo: cinematográfico, luz natural, cores dessaturadas, sem rostos de personagens históricos reais em close (evita "deepfake" de pessoa real).

### C4. Dados de mapa
- Mapa-base: relevo (AWS Terrain Tiles / SRTM) + litoral e países (Natural Earth, domínio público).
- Fronteiras históricas: conjunto aberto *historical-basemaps* (GeoJSON por ano) como ponto de partida + ajuste manual com atlas históricos. Mostrar `FRONTEIRAS APROXIMADAS`.
- Comparações Brasil × Rússia: sempre em **tamanho real** (corrigido pela latitude), nunca usando o tamanho distorcido da projeção de Mercator.

---

## Parte D — Publicação

**Título (opções):**
1. Como a Rússia ficou tão GRANDE? A história do Império Russo no mapa ← principal
2. De vila pagadora de impostos a maior país do mundo: a Rússia no mapa
3. Por que a Rússia é tão grande? 500 anos de expansão no mapa

**Miniatura (conceitos):**
1. Mapa escuro com a Rússia em azul-royal brilhante + Brasil verde pequeno dentro dela, duas vezes, + texto curto: **"CABE 2 BRASIS"**.
2. Lado a lado: pontinho de Moscou em 1300 (pequeno, com seta) × Rússia gigante hoje. Texto: **"1300 → HOJE"**.
3. Retrato de Pedro, o Grande (hexágono) sobre o mapa, olhando para o leste. Texto: **"COMO?"**
→ Fazer o teste A/B nativo do YouTube com os conceitos 1 e 2.
→ **Prontas** em `miniaturas/` (1280×720, PNG e JPG): `miniatura-a-2-brasis` (conceito 1, comparação lado a lado na mesma escala de área, porque um Brasil inteiro não cabe dentro do contorno da Rússia, só a área bate), `miniatura-b-1300-hoje` (conceito 2) e `miniatura-c-pedro-como` (conceito 3, com a pintura de Serov, 1907, domínio público). Subir as 3 no "Testar e comparar" do YouTube Studio.

**Descrição (rascunho):**
> Como um pequeno principado que pagava impostos aos mongóis se tornou o maior país do planeta? Neste vídeo, contamos no mapa 600 anos de história da Rússia: da Rus de Kiev à Horda Dourada, de Ivan, o Terrível, a Pedro, o Grande, da corrida pela Sibéria até a venda do Alasca.
>
> 00:00 O tamanho da Rússia
> 01:25 Rus de Kiev e a chegada dos mongóis
> 03:48 Moscou: de cobradora à "Terceira Roma"
> 07:01 Ivan, o Terrível, e a porta da Sibéria
> 09:54 O Tempo de Dificuldades
> 10:51 O "ouro macio" e a corrida ao Pacífico
> 13:43 Pedro, o Grande
> 16:03 Catarina, a Grande
> 17:40 O século XIX e a venda do Alasca
> 19:51 Por que deu certo?
> 21:12 Do Império à Rússia de hoje
>
> Fontes principais:
> – Janet Martin, *Medieval Russia, 980–1584* (Cambridge University Press)
> – Charles J. Halperin, *Russia and the Golden Horde* (Indiana University Press)
> – Nicholas Riasanovsky & Mark Steinberg, *A History of Russia* (Oxford University Press)
> – W. Bruce Lincoln, *The Conquest of a Continent: Siberia and the Russians*
> – Yuri Slezkine, *Arctic Mirrors: Russia and the Small Peoples of the North*
> – Andreas Kappeler, *The Russian Empire: A Multi-Ethnic History*
> – Geoffrey Hosking, *Russia: People and Empire, 1552–1917*
>
> Fronteiras históricas aproximadas. Pinturas em domínio público (créditos na tela). Algumas cenas são reconstruções feitas com IA e estão identificadas no vídeo.
>
> Créditos:
> – Fronteiras históricas: André Ourednik, *historical-basemaps* (GitHub, licença GPL-3.0), com ajustes manuais.
> – Mapa-base: Natural Earth (domínio público).
> – Música: "Intense Suspense" de Audionautix, licenciada sob Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/). Artista: http://audionautix.com/
> – Demais trilhas e efeitos: Biblioteca de Áudio do YouTube. *(Se alguma faixa pedir atribuição, incluir aqui o texto exato que a Biblioteca mostra.)*
> – Narração gerada com voz sintética (ElevenLabs).

**Checklist de diretrizes do YouTube:**
- [ ] Marcar "Conteúdo alterado ou sintético = SIM" no YouTube Studio se houver cenas realistas geradas por IA (as reconstruções). Mapas e miniaturas estilizadas não precisam.
- [ ] Selo `RECONSTRUÇÃO POR IA` visível em toda cena realista gerada.
- [ ] Narração com voz própria (recomendado). Se usar voz sintética, não imitar nenhuma pessoa real.
- [ ] Trilha da Biblioteca de Áudio do YouTube ou licenciada (guardar a licença).
- [ ] Nada de trechos de outros vídeos/documentários.
- [ ] Violência só sugerida (fumaça, silhuetas); nada de sangue na miniatura e nos primeiros 30 s.
- [ ] Público: "Não é conteúdo para crianças".
- [ ] Fontes na descrição; datas e números conferidos (ver itens marcados "conferir").

**Itens para conferir antes de gravar:** altura de Pedro I (2,03 m é o valor tradicional) · obra exata usada para "Batismo de Kiev" e "Poltava" · status de domínio público de cada pintura no Commons.
