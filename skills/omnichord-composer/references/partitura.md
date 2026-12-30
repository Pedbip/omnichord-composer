# Como escrever a partitura

Esta página apresenta o modo studio. Para acompanhamento automático, saída mono, notas mantidas, perfis vintage, kits, viradas e MIDI, veja [painel](painel.md).

Todos os instantes musicais são em tempos de semínima, a partir de zero dentro de cada compasso. Durações em segundos só em `seconds`, `tail` e `fade`. Afinação em Hz. Exemplo mínimo de dois compassos com seis segundos de música e dois de cauda.

```json
{
  "bpm": 80, "meter": 4, "tail": 2, "voice": "omni1", "sub": 0.36,
  "bars": [
    {"chord":"Gm7", "sweeps":[[0,0,5,0.45,0.8],[2,6,3,0.6,0.5]],
     "melody":[[0.75,"D5",1.25,0.65]], "bass":[[0,0,2,0.64]]},
    {"chord":"C", "sweeps":[[0,0,6,1.1,0.68]], "bass":[], "pad":0.12}
  ]
}
```

## Controles gerais

| Campo | Padrão | Uso |
|---|---|---|
| `bars` | obrigatório | Lista de compassos |
| `bpm`, `meter` | 90, 4 | 20–300 BPM, 3 ou 4 tempos |
| `tail` | 2.4 | Soma ao tempo escrito. Duração = quantidade de compassos × meter × 60 / bpm + tail |
| `seconds` | calculado | Duração absoluta, inclui o fade. Substitui tail. Evite cortar releases. Não estica a peça |
| `fade`, `room` | 0.67, 0.22 | Fade final e volume do ambiente estéreo. Use room 0 para som seco |
| `a4` | 440 | Inteiro de 434 a 446. Só o áudio recebe essa afinação |
| `transpose`, `octave` | 0, 0 | −6 a +6 semitons na placa, cama harmônica e baixo. O teclado usa octave (−1, 0, 1). Ao mudar o tom de toda a peça, transponha também as notas da melodia |
| `lufs`, `seed` | −16, 84 | Alvo de volume integrado limitado pelo teto de pico de amostra de 0,80, e semente de variações minúsculas de ataque, intensidade e ruído |

Para encaixar N compassos num corte de S segundos com T segundos finais, use `bpm = 60 × N × meter / (S − T)`. Comece com 1,5–2,5 s de cauda e ajuste ouvindo. Se o corte for longo, renderize em blocos musicais com cauda e faça a transição na edição. O render usa memória proporcional à duração.

## Dentro de cada compasso

- `chord` aceita C, Db, D, Eb, E, F, F#, G, Ab, A, Bb, B ou enarmônicos com sustenido e bemol. Sufixos válidos em `C Cm C7 Cmaj7 Cm7 Caug Cdim Csus4 Cadd9`. Também aceita CM7. Ausente equivale a C.
- `sweeps` contém gestos `[tempo, posição inicial, posição final, duração da passada, intensidade]`. Posições inteiras de 0 a 12. O último ataque cai no fim da passada. Inverta os índices para descer. Faça `[2,4,4,0,0.7]` para tocar um ponto isolado. Padrão `[[0,0,5,0.48,0.7]]`. Os saltos de oitava fazem parte da placa.
- `melody` contém `[tempo, nota com oitava ou MIDI, duração, intensidade]`. Padrão vazio. O teclado é uma gravação em camada separada. Em omni1 use uma linha monofônica. Se houver teclas sobrepostas, a última tecla ganha prioridade até a soltura, quando a anterior volta a soar.
- `bass` usa o mesmo formato. Inteiro aqui significa distância em semitons da fundamental grave, ou use uma nota como "A2". Padrão `[[0,0,1.7,0.67]]`.
- `level` multiplica o compasso inteiro. Padrão 1. Intensidades e ganhos geralmente ficam entre 0 e 1. Para silêncio use level 0. Para desligar só uma parte use lista vazia ou ganho zero.

Os campos seguintes aceitam valor global e substituição por compasso.

| Campo | Padrão | Escolhas |
|---|---|---|
| `voice` e `key` | omni1 e omni2 | Placa e teclado. Opções `omni1 omni2 harp celeste piano guitar fm organ vibes banjo` |
| `main`, `sub`, `keySub` | 1, 0.31, 0.13 | Ganhos da placa principal e auxiliar e do auxiliar de teclado |
| `sustain` | 1.15 | Multiplicador positivo da soltura, também do decaimento dos pulsos. Experimente 0.6 a 3 |
| `pad` | 0.26 | Volume do acorde sustentado durante o compasso. Zero para retirar |
| `rhythm` | off | `rock1 rock2 slowrock country swing disco hiphop funk bossanova` em 4/4 ou `waltz` em 3/4 |
| `drum` | 0.65 | Volume da percussão, experimente 0.25–0.45 sob diálogos |

No preset 0, o arquivo MIDI é tipo 1, com 960 pulsos por semínima. Os canais 1, 2, 3, 4 e 10 levam placa, acordes, baixo, auxiliar e bateria. 5 e 6 recebem as duas camadas adicionais de teclado. O programa de cada trilha é uma aproximação General MIDI. Para reproduzir exatamente o arranjo sintetizado, guarde o JSON junto do WAV e da versão da skill. O MP3 depende do suporte MPEG de libsndfile. Se indisponível, rode sem `--mp3`.
