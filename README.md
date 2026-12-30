# Omnichord Composer

**Uma skill para agentes de IA comporem trilhas originais com a sonoridade do Suzuki Omnichord.** Descreva a cena ao Codex, ao Claude Code ou a outro agente que leia instruções do projeto. O agente escreve as notas, os acordes e os movimentos sobre a placa em uma partitura JSON. O sintetizador em Python toca a partitura e exporta WAV, MP3 e MIDI.

> Crie 30 segundos de música para uma cena de reencontro. Comece com a harpa sozinha, deixe espaço para a fala e faça as cordas entrarem aos 15 segundos. Termine com duas notas bem espaçadas.

O áudio é gerado no computador, em CPU. Depois da instalação, o sintetizador funciona offline, sem chaves de API. O agente de IA que escreve a música pode precisar da própria conexão ou assinatura.

## Ouça o resultado

| Prévia em MP3 | Tempo | O que ouvir |
|---|---:|---|
| [Vagalumes na varanda](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previas/Vagalumes-na-varanda.mp3) | 45 s | Trilha original em ré menor. [Partitura](skills/omnichord-composer/assets/vagalumes.json) · [MIDI](previas/Vagalumes-na-varanda.mid) |
| [Dez timbres do OM-108](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previas/Dez-timbres.mp3) | 31 s | A mesma passagem muda de timbre a cada três segundos |
| [Dois kits de bateria](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previas/Baterias.mp3) | 11 s | O kit clássico entra aos cinco segundos e repete os mesmos 14 ataques |
| [Painel em ação](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previas/Painel.mp3) | 12 s | Acompanhamento sincronizado, troca de acorde, parada e solo de teclado |
| [Timbres históricos](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previas/Historicos.mp3) | 31 s | Harpa, pulso, cordas, marimba, tambor de aço, flauta, metais, órgão jazz, sinos e sintetizador |

[Baixe o guia de escuta em HTML](https://github.com/Pedbip/omnichord-composer/raw/refs/heads/main/docs/Guia-Omnichord.html) e abra o arquivo no navegador. As cinco faixas estão incorporadas. Troque de acorde, afinação ou transposição para consultar as notas e frequências da placa sem instalar Python.

## O que é um Omnichord?

A Suzuki lançou o Omnichord em 1981. É um instrumento eletrônico que combina botões de acordes, uma placa sensível ao toque chamada *strumplate* e acompanhamento de baixo e bateria. Com uma mão você escolhe a harmonia. Com a outra, desliza o dedo sobre a placa. Quanto mais rápido o movimento, menor o intervalo entre os ataques. Um toque isolado destaca uma nota. [História e funcionamento segundo a Suzuki](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/).

A referência principal deste projeto é o **OM-108**. A seleção Omni 1 combina um pulso suave com tremolo. Omni 2 mantém o mesmo pulso e mistura cordas sintetizadas. Para ouvir a diferença, compare os seis primeiros segundos da [demonstração de timbres](previas/Dez-timbres.mp3). [Tabela de vozes do fabricante](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-36.htm).

![Placa de dó maior. As posições de 0 a 12 percorrem dó, mi, sol e retornam à tônica quatro oitavas acima.](docs/placa.svg)

Em dó maior, a passagem começa em **dó 4, mi 4, sol 3**. Esse sol mais grave faz parte do gesto. O instrumento agrupa as notas entre fá sustenido e fá e reposiciona em outra oitava as que passam do limite. O desenho se repete até dó 8. [Diagrama original da placa](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-35.htm).

## Como funcionam os 108 acordes

São **12 fundamentais × 9 tipos de acorde**. A cifra escolhe três notas para a placa. A tabela mostra a disposição usada pelo programa para a fundamental dó. Com outra fundamental, os mesmos intervalos são aplicados a partir dela.

| Cifra | Tipo | Notas da placa | Cor musical |
|---|---|---|---|
| `C` | Maior | Dó · Mi · Sol | Repouso |
| `Cm` | Menor | Dó · Mi♭ · Sol | Introspecção |
| `C7` | Sétima dominante | Dó · Mi · Si♭ | Tensão que pede resolução |
| `Cmaj7` | Sétima maior | Dó · Mi · Si | Suavidade com leve atrito |
| `Cm7` | Sétima menor | Dó · Mi♭ · Si♭ | Melancolia suave |
| `Caug` | Aumentado | Dó · Mi · Sol♯ | Instabilidade |
| `Cdim` | Diminuto no OM-108 | Dó · Mi♭ · Lá | Passagem tensa |
| `Csus4` | Quarta suspensa | Dó · Fá · Sol | Suspensão da terça |
| `Cadd9` | Nona adicionada | Dó · Ré · Sol | Abertura sem terça |

O OM-108 omite a quinta nos acordes de sétima e trata o diminuto como uma sétima diminuta sem a quinta. Isso explica o lá em `Cdim`. Consulte o [manual de acordes](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_En/Play_En-9.htm) e a [explicação da Suzuki sobre o diminuto](https://www.suzuki-music.co.jp/support/faq/?child_category=&keyword=&parent_category=&question_id=55236).

Para `add9`, adotamos a omissão da terça com base em [uma medição independente](https://www.reddit.com/r/Omnichord/comments/1ent5wx/the_om108_only_has_96_chords/). A ordem dos contatos é estimada. O campo `add9` aceita `no3`, `fifthFirst` ou `no5` para comparar as três disposições disponíveis.

[Consultar todas as 1.404 posições](skills/omnichord-composer/references/placa.csv) · [Frequências MIDI com lá de 434 a 446 Hz](skills/omnichord-composer/references/frequencias.csv)

## Comece com um agente de IA

Use Python 3.10 ou superior e Git. No Windows, se necessário, substitua `python` por `py`. No macOS ou Linux, use `python3` quando esse for o comando disponível.

```sh
git clone https://github.com/Pedbip/omnichord-composer.git
cd omnichord-composer
python preparar.py --agente ambos --testar
```

O instalador cria um ambiente Python isolado, instala as dependências, testa o motor e registra a skill **neste projeto** para Codex e Claude Code. A primeira demonstração fica em `saida/teste/Painel.mp3`. Abra a pasta no agente ou inicie uma nova sessão nela.

- Para usar só um cliente, troque `ambos` por `codex` ou `claude`.
- Para registrar a skill também em outros projetos do seu usuário, use `python preparar.py --agente ambos --usuario`. A instalação preserva versões diferentes que já existam.
- Para usar só o sintetizador, execute `python preparar.py`. Os arquivos [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) e [SKILL.md](skills/omnichord-composer/SKILL.md) explicam a tarefa a agentes que leem o repositório.

Um pedido para experimentar

> Use a skill omnichord-composer. Escreva uma valsa de 20 segundos em sol menor com Omni 1 e bateria clássica. Faça uma pausa antes da última passada. Salve o áudio em WAV e MP3, o MIDI e a partitura JSON.

Para revisar, peça algo como “mantenha a melodia, tire a bateria dos dois primeiros compassos e faça a última nota durar mais”. O agente edita o JSON. Assim dá para mudar uma passagem sem perder o resto da composição.

## Toque uma partitura pelo terminal

```sh
python compor.py --score skills/omnichord-composer/assets/vagalumes.json --out saida/vagalumes --mp3
python compor.py --demo --out saida/timbres --mp3
```

O primeiro comando recria a trilha de 45 segundos. O segundo compara os dez timbres. Ambos geram WAV estéreo de 48 kHz e 24 bits, MIDI tipo 1 e MP3. Para saída mono seca, escolha `"output": "line"` na partitura. O MIDI guarda a execução e pode soar diferente conforme o instrumento usado para reproduzi-lo.

### Escreva seus primeiros oito segundos

Salve como `cena.json` e execute `python compor.py --score cena.json --out saida/cena --mp3`.

```json
{
  "bpm": 80,
  "meter": 4,
  "tail": 2,
  "voice": "omni1",
  "sub": 0.32,
  "bars": [
    {"chord": "Gm7", "sweeps": [[0, 0, 5, 0.5, 0.75], [2, 5, 3, 0.6, 0.5]]},
    {"chord": "C", "sweeps": [[0, 0, 6, 1.1, 0.7]], "bass": []}
  ]
}
```

Cada linha de `sweeps` descreve um movimento. Em `[0, 0, 5, 0.5, 0.75]`, o dedo começa no tempo zero, percorre os contatos 0 a 5 em meio tempo e toca com intensidade 0,75. Os dois compassos duram seis segundos. A cauda acrescenta dois segundos para o som desaparecer.

## Até onde vai a emulação

A skill oferece os dez pares de vozes do OM-108, timbres inspirados em gerações anteriores, 19 estilos rítmicos, dois kits com 14 sons cada, quatro presets de transmissão MIDI e um modo de estúdio para edição. Os modos manual, automático e teclado são programados por eventos. O sintetizador gera os sons por fórmulas e os ritmos são arranjos próprios.

A configuração musical do agente já vem no repositório. **A calibração física depende de gravações do seu instrumento.** Os exemplos usam síntese, sem amostras de fábrica. É possível medir notas próprias com `calibrar.py`, aplicar um perfil com `--profile` ou tocar WAVs isolados com `--samples`. O [manual do painel](skills/omnichord-composer/references/painel.md) explica o processo e o envio MIDI opcional.

## Referências do projeto

- [Escrever e editar partituras](skills/omnichord-composer/references/partitura.md)
- [Modos, kits, perfis históricos, MIDI e calibração](skills/omnichord-composer/references/painel.md)
- [Pesquisa sobre o instrumento e medições da síntese](skills/omnichord-composer/references/omnichord.md)
- [Testes reproduzíveis](skills/omnichord-composer/scripts/verificar.py) com `python preparar.py --testar`

Projeto independente inspirado nos instrumentos da Suzuki.
