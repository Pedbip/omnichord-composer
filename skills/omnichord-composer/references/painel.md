# Painel, saída MIDI e calibração • versão 2

Os modos são programados por compasso e por evento na partitura JSON. A skill simula uma execução, gera áudio e pode transmitir uma sequência preparada. O controle ao vivo por gestos físicos exigiria uma interface adicional. Para as listas de notas e intensidades, veja [partitura](partitura.md). Exemplos completos em [painel](../assets/painel.json) e [baterias](../assets/baterias.json).

## Execução

| Campo | Funcionamento |
|---|---|
| `mode` | `studio`, padrão, permite gravar placa e teclado juntos. `manual` sustenta acordes. `auto` programa baixo e acordes conforme o ritmo. `keyboard` transforma o painel em teclado e bateria |
| `output` | `studio`, estéreo com sala, ou `line`, mono sem sala, mais próximo da saída de linha. Vale para a peça toda |
| `hold` | Verdadeiro por padrão. Sem nova cifra, conserva a harmonia nos modos manual e auto. Use `"chord":"-"` para limpar. Quando falso, `chordLength` determina quantos tempos o acorde permanece apertado, padrão 1 |
| `press` | Instante do novo acorde dentro do compasso. Padrão zero. Se atrasar o ataque, deixe o início do compasso livre de passadas. A mudança de cifra é por compasso |
| `sync` | Falso inicia o ritmo diretamente, inclusive sem acorde. Verdadeiro aguarda o ataque da cifra para disparar a batida e continua no compasso seguinte. Inativo em keyboard |
| `instantOff` | Tempo local da parada. Em Sync, interrompe a execução e apaga o acorde retido. Com início direto não para o ritmo. Em keyboard dispara palmas. Use `output: line` para não deixar cauda da sala |
| `sweeps` | Nos modos manual e auto, escreva os gestos explicitamente. O sexto valor opcional define por quantos tempos o dedo permanece em cada contato. Exemplo `[0,2,2,0,0.8,2]` |
| `voice`, `key` | Em keyboard, `key` assume `voice` quando omitido. Não use passadas em keyboard. Para Omni 1, segure uma tecla sob outra para ouvir o retorno à tecla anterior. A melodia pode cruzar compassos |
| `add9` | Para a peça toda. `no3` usa graus 1, 2, 5. `fifthFirst` usa 1, 5, 2. `no5` recupera 1, 3, 2 da v1. A ordem da placa é uma estimativa |
| `kit` | `om108` ou `om84` com envelopes, filtro e afinação diferentes. Cada kit tem os 14 sons do mapa de bateria |
| `hits` | Lista de `[tempo, número MIDI, intensidade]`. Um quarto valor opcional determina quantos tempos manter o contato para repetir em colcheias quando o ritmo estiver ligado |
| `fill` | Verdadeiro insere uma virada no último tempo do padrão. `bassLevel` regula o baixo automático. Em auto escreva `bass` para substituí-lo ou `bass: []` para silenciá-lo |
| `memory` | Lista global de até 120 cifras, uma por compasso, com repetição circular. Uma cifra explícita no compasso tem prioridade |
| `vibrato` | Profundidade global em cents, padrão zero. Experimente 8 a 18 cents a 5,1 Hz |

O tempo de início deve ser menor que o número de tempos do compasso. Um gesto pode sustentar a última nota além da barra. Distribua os ataques de uma passada dentro do mesmo compasso. Use o modo studio para sobrepor modos incompatíveis no aparelho. Em auto, selecione um `rhythm`. Sem ritmo o acorde é contínuo.

### Referências históricas

`model` escolhe um ponto de partida para timbre, camada auxiliar e bateria. Ele deixa disponíveis os demais timbres para arranjos híbridos. O mapa de notas e as funções seguem a arquitetura desta skill baseada no OM-108. Os perfis não simulam firmware individual.

| model | Ponto de partida | Sugestões de timbre |
|---|---|---|
| `om27` | Harpa simples e kit clássico | `om27` |
| `om36`, `om84` | Pulso, segunda camada padrão apenas no 84 | `om84` |
| `om100`, `om200m` | Violão | `guitar piano banjo jazzorgan flute organ chimes brass vibes synth` |
| `om150`, `om250m`, `om300` | Pulso sem segunda camada | `om84 guitar harp banjo strings piano organ celeste marimba steeldrum` |
| `om108` | Omni 1 com tremolo | Dez seleções do manual |

Além dos dez ritmos modernos, use `rock3 march blues jazz latin samba bluegrass foxtrot tango` em 4/4. Cada desenho é uma interpretação. As viradas e a troca de kits podem ser feitas em qualquer perfil.

### MIDI

`preset` vale para o arquivo MIDI. Escolha 0 para edição GM em sete partes e notas 0–127. Na oitava superior do teclado Omni 1/2, a auxiliar que ultrapassaria 127 fica em silêncio. A principal não é transposta para caber. Os presets físicos aceitam notas 12–120, usam velocidade fixa e não enviam troca de programa. Preset 1 transmite canais 1–3, 2 transmite 1–4, 3 transmite 1–4 e 10, 4 transmite apenas 1. Teclado e placa compartilham o canal 1. Nos presets 2 e 3, o canal 4 duplica as notas para uma voz externa. Omni 1 transmite todas as teclas, inclusive quando a saída local é monofônica. [Mensagens e roteamento da Suzuki](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_function_En/Play_function_En-29.htm)

`volumeCC` e `decayCC` são falsos por padrão. Ative-os para enviar CC7 por canal e CC72 e CC75 nas vozes da placa. Com decayCC desligado, a simulação acrescenta à duração das notas uma soltura proporcional ao sustain. Os valores dos controles e a velocidade fixa de 96 são aproximações. Para misturas muito diferentes, regule os volumes no receptor. O MIDI não incorpora afinação fina, amostras ou efeito de sala.

Para simular a transmissão, acrescente `--dry-midi` à renderização. Abra `.midi.txt` para conferir mensagens e tempos. O relógio envia 24 pulsos por semínima. Start e Stop acompanham o ritmo. O preset 4 exclui essas três mensagens. Active Sensing dispara a cada 250 ms e pode ser desligado com `"activeSense":false`. Eventos de tempo real ficam fora do arquivo .mid. A transmissão assume preset 1 se o arquivo estiver em modo studio. Prefira declarar o preset no JSON.

Para transmitir a um equipamento ou porta virtual quando solicitado, instale `python-rtmidi` e liste os destinos com `python -c "import mido; print(mido.get_output_names())"`. Acrescente `--port "nome exato"` ao comando de renderização. A opção de teste tem precedência sobre a porta. A reprodução usa o relógio do computador e pode ter jitter. O OM-108 tem MIDI OUT, portanto o destino precisa ser outro receptor MIDI.

### Calibrar com uma gravação própria

Grave notas isoladas secas, sem música de fundo, com uma camada por vez. Use ao menos 1,5 s por nota, em várias regiões do instrumento, em WAV. Deixe o dedo na placa, use sustain 1 no render de conferência e evite distorção. Nomeie os arquivos com a voz interna e o número MIDI, por exemplo `pulse_57.wav`, `pulse_69.wav`, `pulse_81.wav` e `trem_69.wav`. Consulte `VOICES` e `LEGACY` em omni.py. Cada pasta deve conter apenas as notas de referência.

```sh
python scripts/calibrar.py notas --a4 440 --out perfil.json
python scripts/omni.py --score assets/painel.json --profile perfil.json --out teste --mp3
```

O calibrador mede a frequência central, amplitudes dos harmônicos, ataque e decaimento. Quando encontra modulação estável em trem ou vibes também ajusta a taxa e a profundidade. A síntese usa a referência mais próxima por voz e conserva a frequência temperada solicitada. Funciona melhor para pulsos e outras notas harmônicas. Para sons com parciais inarmônicos, mantenha a voz original se o ajuste reduzir a fidelidade. A bateria, curvas de soltura e filtros do alto-falante não são calibrados por esse método.

### Tocar uma nota gravada diretamente

Com `--samples notas`, cada WAV próprio com a altura exata substitui a síntese daquela voz e nota. A opção é útil para preservar o ataque e os parciais de timbres metálicos. A pasta usa a mesma convenção de nomes de calibrar.py. Grave apenas uma nota por arquivo, sem silêncio antes do ataque, com duração suficiente para sustentar a passagem. O programa escolhe o canal com mais variação, converte para 48 kHz e aplica a soltura. Mantenha Lá 440 Hz e vibrato do programa em zero. Notas sem arquivo usam o perfil, quando indicado, ou a síntese interna. A skill vem sem amostras de fábrica.
