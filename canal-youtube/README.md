# Canal YouTube: "Quanto custa viver?"

Material do canal de documentários sobre custo de vida e vida em outros países, em PT-BR.

## Documentos

- Roteiro do vídeo 1 (Suíça): https://claude.ai/artifact/VhvnN3k4e8TZhP6WGQMkyX
- Plano dos 20 primeiros vídeos: https://claude.ai/artifact/1CXL1fi2WvWQS7foUeqLVS

## Amostra do gancho da Suíça (`suica/`)

| Arquivo | O que é |
| --- | --- |
| `amostra_suica_gancho.mp4` | Amostra de 49 s, 1080p, só com animação em código |
| `narracao.mp3` | Narração do ElevenLabs (voz "Lucas - Deep & Profound Narrator", modelo eleven_v4) |
| `words.json` | Tempo de cada palavra da narração: `[texto, início, fim]`, em segundos |
| `render.py` | Gera o vídeo: animações e legendas sincronizadas com `words.json` |

Para gerar o vídeo de novo (precisa de Python com Pillow, ffmpeg e a fonte Inter):

```bash
cd canal-youtube/suica && python3 render.py narracao.mp3 amostra.mp4
```

Para gerar só alguns quadros PNG de conferência, acrescente um terceiro argumento: `python3 render.py narracao.mp3 prev preview`.

## Próximo passo

Refazer a amostra com vídeos de banco do Pixabay ao fundo. A chave fica na variável de ambiente `PIXABAY_API_KEY`, cadastrada nas configurações do ambiente e nunca no código. Os sites `pixabay.com` e `cdn.pixabay.com` já estão liberados na rede do ambiente.

## Pendências

- Câmbio: o roteiro e a amostra usam CHF 1 = R$ 6,40 (junho de 2026). Atualizar para a cotação do dia.
- Música de fundo com licença.
- Nome definitivo do canal. "QUANTO CUSTA VIVER?" no canto do vídeo é provisório.
