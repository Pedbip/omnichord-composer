# Omnichord • guia de timbres, frequências e execução

O **Suzuki OM-108** é a referência para a placa, os dez pares de vozes, os ritmos e a afinação desta skill. O OM-84 é a principal referência histórica para a harpa de pulso. A última seção compara as gerações antigas. O objetivo é escrever trilhas originais com o gesto e as cores desse instrumento.

**Como ler os dados.** As funções e os limites do aparelho vêm do [manual de operação, páginas impressas 14–52](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=15) e da [apresentação técnica da Suzuki](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/). As frequências das notas nas tabelas são cálculos de temperamento igual. As curvas, os valores de síntese e os espectros medidos neste projeto pertencem à emulação. Não encontrei nas fontes consultadas uma caracterização laboratorial de cada circuito, tecla e amostra PCM. Para comparar fidelidade, seria preciso gravar saídas isoladas do aparelho.

## 1. O gesto que define o som

A mão esquerda seleciona uma harmonia. A direita percorre uma placa sensível ao toque, chamada *strumplate*. A placa repete três componentes do acorde por quatro oitavas e termina com o primeiro componente quatro oitavas acima. A velocidade do dedo determina o intervalo entre ataques. Um toque isolado destaca uma nota, uma série de toques desenha um arpejo e o contato prolongado permite que uma voz contínua permaneça soando. O controle de sustain afeta as duas camadas juntas. O volume de cada camada é independente. [Suzuki, execução na placa](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_En/Play_En-10.htm)

A página 49 do manual mostra as notas em **grupos de fá sustenido a fá**. O modelo usa o primeiro grupo F#3–F4. Mantém a ordem dos graus mesmo quando uma nota cruza o limite e volta uma oitava. Essa é a diferença que se ouve ao trocar de acorde sem mudar o movimento dos dedos. [Suzuki, diagrama da placa](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-35.htm)

| Acorde | Posições 0 a 2 | 3 a 5 | 6 a 8 | 9 a 11 | 12 |
|---|---|---|---|---|---|
| G | G3 B3 D4 | G4 B4 D5 | G5 B5 D6 | G6 B6 D7 | G7 |
| C | C4 E4 G3 | C5 E5 G4 | C6 E6 G5 | C7 E7 G6 | C8 |

Para conferir outras cifras, [placa.csv](placa.csv) contém 1.404 posições calculadas, uma linha por acorde e contato. Os dois desenhos acima são os exemplos publicados. O restante extrapola a mesma regra. As posições de 0 a 12 são índices do programa.

## 2. As dez seleções e suas camadas

Os nomes e pares vêm da [tabela de vozes da Suzuki](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-36.htm). No aparelho, Omni 1 e 2 compartilham a geração analógica do pulso clássico. Os demais timbres principais usam PCM, isto é, som digital amostrado. O sintetizador Python gera cada camada por fórmulas, sem copiar amostras. Os tempos indicam onde ouvir cada opção em **Dez timbres**, sempre com o mesmo gesto em sol maior.

| Início | Seletor e código | Camada principal | Camada secundária | Sugestão de execução |
|---|---|---|---|---|
| 0 s | Omni 1 · omni1 | Mellow Pulse | Tremolo Pulse | Rasgueado curto, com leve pulsação no fim |
| 3 s | Omni 2 · omni2 | Mellow Pulse | Synth Strings | Abrir o gesto sobre o acorde e deixar as cordas aparecerem |
| 6 s | Harp · harp | Harpa orquestral | Synth Strings | Variar direção e extensão do gesto |
| 9 s | Celeste · celeste | Celesta percutida | Synth Strings | Poucos ataques agudos e bastante espaço |
| 12 s | A. Piano · piano | Piano de cauda | Synth Strings | Alternar grupos rápidos com uma nota sustentada |
| 15 s | Guitar · guitar | Violão de aço | Cordas em oitavas | Abafar entre batidas |
| 18 s | FM Piano · fm | Piano elétrico digital | Mellow Synth Pad | Usar a camada macia para prolongar a harmonia |
| 21 s | Organ · organ | Órgão com chorus | Cordas em oitavas | Sustentar contatos e evitar acúmulo de graves |
| 24 s | Vibes · vibes | Vibrafone | Synth Strings | Tocar pontos separados como baquetas |
| 27 s | Banjo · banjo | Banjo de cinco cordas | Synth Strings | Alternar dedos com notas curtas |

**Teste útil.** Com `sub` em zero, os dois Omni em modo placa têm a mesma voz principal. Ao subir esse controle, o primeiro ganha oscilação de volume, enquanto o segundo ganha uma camada com ataque mais lento. No manual, órgão, cordas e pad aparecem como vozes contínuas. As demais decaem. A placa física também permite isolar a voz secundária zerando Main.

## 3. Afinação, alcance e parciais

O ajuste de fábrica é **A4 = 440 Hz**. O OM-108 permite 434–446 Hz em passos de 1 Hz. A transposição de acordes e placa vai de −6 a +6 semitons. A melodia do teclado tem mudança independente de uma oitava para baixo ou para cima. [Manual, pp. 32–36](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=33)

Usamos C4 = MIDI 60, A4 = MIDI 69. Em temperamento igual, `f(n) = A4 × 2^((n − 69)/12)`. Uma oitava dobra a frequência. Um semitom multiplica por aproximadamente 1,059463. O nome da oitava pode variar em algumas estações de áudio. O número MIDI elimina a ambiguidade. [Acústica musical da UNSW](https://newt.phys.unsw.edu.au/jw/notes.html)

| Nota | MIDI | Hz a 440 | Interpretação |
|---|---|---|---|
| F#3 | 54 | 185,00 | Início do primeiro grupo da placa modelada |
| G3 | 55 | 196,00 | Primeiro contato em G e terceiro em C |
| C4 | 60 | 261,63 | Dó central |
| E4 | 64 | 329,63 | Terça maior de C |
| F4 | 65 | 349,23 | Fim do primeiro grupo |
| A4 | 69 | 440,00 | Referência |
| A5 | 81 | 880,00 | Oitava superior |
| G7 | 103 | 3.135,96 | Último contato de G |
| C8 | 108 | 4.186,01 | Último contato de C |
| F8 | 113 | 5.587,65 | Último contato de F |

A extensão de uma única passada é de quatro oitavas entre as pontas. Reunindo as doze fundamentais, o intervalo calculado vai de F#3 a F8 antes da transposição. O intervalo MIDI 12–120 da ficha de implementação cobre várias funções do instrumento. Não representa uma única passada. [frequencias.csv](frequencias.csv) inclui a escala MIDI inteira, 0–127, nas 13 afinações, inclusive notas externas à placa.

### O que se ouve além da frequência fundamental

Ao tocar lá 440, a altura pode permanecer a mesma enquanto mudam a energia em 880, 1.320, 1.760 Hz e outros parciais, o ruído do ataque, o decaimento e a modulação. No tremolo, a intensidade varia. No vibrato, varia a altura. O som metálico de um instrumento percutido também pode conter parciais que não são múltiplos inteiros da fundamental.

**Medições da nossa síntese.** A tabela resume o ataque de A4 com apenas Main ativo. Cada par mostra frequência em Hz e nível em dB relativo ao pico da janela. Valores próximos a um inteiro foram arredondados. Um centroide alto indica mais peso nas frequências superiores naquela janela.

| Voz | Três picos fortes em Hz (dB) | Centroide, Hz |
|---|---|---|
| Omni 1 e 2 | 440 (0), 880 (−4,8), 2.200 (−15,3) | 1.183 |
| Harpa | 440 (0), 880 (−7,5), 1.320 (−12,9) | 812 |
| Celesta | 440 (0), 1.755 (−13,0), 881 (−17,9) | 918 |
| Piano | 440 (0), 881 (−6,0), 1.322 (−12,4) | 910 |
| Violão | 440 (0), 880 (−5,5), 1.760 (−13,3) | 970 |
| FM | 440 (0), 1.320 (−11,6), 2.200 (−19,2) | 792 |
| Órgão | 440 (0), 880 (−4,2), 660 (−10,5) | 867 |
| Vibrafone | 440 (0), 1.759 (−13,6), 4.408 (−25,7) | 841 |
| Banjo | 880 (0), 440 (−1,8), 1.320 (−4,5) | 1.212 |

**Método reproduzível.** `python scripts/espectro.py references` cria [espectro.csv](espectro.csv) para as duas camadas de cada seletor. Nota de 1 s, sustain 1,15, 48 kHz, sem ambiente ou processamento de saída. Janelas Hann de 0–160 e 180–940 ms, FFT preenchida com zeros até 192.000 pontos. O passo de 0,25 Hz na grade da FFT não determina a precisão física. A separação espectral depende da janela. O centroide pondera pela magnitude e o algoritmo guarda até oito picos acima de −55 dB por janela, espaçados por pelo menos 12 Hz.

**Escolhas de projeto.** O pulso usa até 17 harmônicos, ciclo ativo de 29,5%, suavização em torno de 2,5 kHz, ataque exponencial de 4 ms e constante de decaimento de 0,48 s multiplicada pelo sustain. O tremolo auxiliar usa 5,65 Hz, o vibrafone 4,9 Hz. O FM usa portadora em f e moduladora em 2f, índice decrescente. A celesta mistura relações de 1, 2,003, 3,99, 5,46 e 9,1. A filtragem evita parciais aditivos acima de 21,6 kHz. São decisões de programação para esta paleta. A [coleção de esquemas de serviço](https://www.omnichord-heaven.com/service/schematics.html) inclui o [circuito do OM-84](https://www.omnichord-heaven.com/service/OM-84_schematics.pdf), mas não valida esses parâmetros como valores medidos de fábrica.

## 4. Botões e 108 acordes

Há 38 botões físicos e 12 fundamentais, organizadas pelo ciclo de quintas. Na ordem do painel, Ré♭, Lá♭, Mi♭, Si♭, Fá, Dó, Sol, Ré, Lá, Mi, Si e Fá♯. As três fileiras básicas e suas combinações dão nove qualidades para cada fundamental. A tabela mostra o caso de dó. [Manual, pp. 14–16](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=15)

| Cifra | Botões físicos | Semitons no programa | Classes tocadas |
|---|---|---|---|
| C | C maior | 0, 4, 7 | C E G |
| Cm | C menor | 0, 3, 7 | C Eb G |
| C7 | C sétima | 0, 4, 10 | C E Bb |
| Cmaj7 | C maior + C sétima | 0, 4, 11 | C E B |
| Cm7 | C menor + C sétima | 0, 3, 10 | C Eb Bb |
| Caug | As três fileiras de C | 0, 4, 8 | C E G# |
| Cdim | C maior + C menor | 0, 3, 9 | C Eb A |
| Csus4 | C maior + F sétima | 0, 5, 7 | C F G |
| Cadd9 | C maior + F menor | 0, 2, 7 | C D G |

A [FAQ oficial da Suzuki](https://www.suzuki-music.co.jp/support/faq/?child_category=&keyword=&parent_category=&question_id=55236) confirma que dim usa a sétima diminuta sem a quinta. Assim, Cdim soa com lá, dó e mi bemol. Para o add9, o manual informa os botões. [Um teste independente com afinador](https://www.reddit.com/r/Omnichord/comments/1ent5wx/the_om108_only_has_96_chords/) sugere omissão da terça. A versão 2 adota C, D e G para Cadd9, com a ordem estimada. Para testar a sequência C, G, D use fifthFirst. Para recuperar a versão anterior C, E, D, use no5.

## 5. Modos e acompanhamento

| Controle do instrumento | Efeito musical |
|---|---|
| Manual | O acorde soa diretamente. Útil para introduções em tempo livre |
| Auto | O ritmo conduz o baixo e os ataques de acorde |
| Chord Hold | Mantém a harmonia quando a mão sai do botão |
| Rhythm Start | A bateria pode começar sozinha. Permite introduções antes do baixo |
| Sync Start | O acorde dispara o início do ritmo |
| Instant OFF | Interrompe os sons na operação sincronizada. Com Start selecionado, mude para Sync Start antes de parar |
| Keyboard | Converte parte do painel em teclado de 20 teclas e atribui sons de bateria aos demais controles |
| Classic Mode | Usa os sons de bateria do OM-84. Preserva a seleção de padrão |

Há dez estilos no OM-108. A coluna da direita descreve **as batidas autorais do programa**, sem transcrever padrões da ROM. No aparelho, a troca de padrão durante a execução entra no compasso seguinte. [Manual, pp. 19–31 e 37–38](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=20)

| Ritmo | Leitura no Python |
|---|---|
| Rock 1 | Bumbo em 1 e 3, caixa em 2 e 4 |
| Rock 2 | Bumbo antecipado, caixa regular |
| Slow Rock | Chimbal em tercinas |
| Country | Aro e pulsação em semínimas |
| Swing | Chimbal com subdivisão ternária desigual |
| Disco | Bumbo nos quatro tempos |
| Hip Hop | Caixa no terceiro tempo e chimbal em semicolcheias |
| Funk | Acentos deslocados do bumbo e da caixa |
| Bossa Nova | Aro em ciclo de dois compassos, conga, maracas e antecipações |
| Waltz | Compasso de três tempos, grave no primeiro |

Para o kit clássico, o manual manda ligar segurando Swing/Waltz. Para voltar ao kit normal, ligar segurando Country/Bossanova. No Python, escolha om84 ou om108 em kit. Há 14 sons de percussão em cada um. O arranjo aceita troca por compasso e eventos de parada.

**Teclado.** A seleção Omni 1 torna-se monofônica com pulso contínuo e auxiliar uma oitava acima. O aparelho prioriza a última tecla e pode retornar à anterior quando ela é solta. Omni 2 usa pulso com decaimento e dobra na oitava de cima. As outras seleções permitem polifonia. Na função de bateria, tocar a placa com o ritmo ligado repete os ataques enquanto o dedo permanecer ali. Os botões disparam sons individuais. A placa de parada passa a acionar palmas. No arquivo de produção, teclado e placa são camadas sobrepostas como duas tomadas. Essa sobreposição não exige que o hardware tenha dois modos ativos ao mesmo tempo.

**Modos musicais.** Dórico, lídio e outros modos são escolhas de composição. O painel oferece qualidades de acorde. Para uma cor dórica, experimente destacar a sexta maior sobre uma tônica menor no teclado. Para uma cor lídia, destaque a quarta aumentada sobre uma harmonia maior. A placa permanece restrita às notas de cada acorde selecionado.

## 6. MIDI e saídas

[Manual, pp. 39–44](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=40). A conexão do OM-108 é MIDI OUT. As mensagens de nota transportam eventos, e o áudio do timbre interno sai por Line Out mono ou fones. O aparelho tem alto-falante de 10 cm, potência declarada de 4,3 W e alimentação por oito pilhas AA ou adaptador de 12 V / 1 A. A espacialização estéreo da trilha é da produção.

| Preset físico | Canais transmitidos | Uso |
|---|---|---|
| 1 | 1, 2, 3 | Principal, acorde e baixo |
| 2 | 1 a 4 | Acrescenta a voz secundária |
| 3 | 1 a 4 e 10 | Inclui a bateria |
| 4 | 1 | Apenas a placa ou a melodia |

Clock, Start e Stop são enviados nos presets 1 a 3. O envio opcional de volume usa CC7. Release e decay usam CC72 e CC75 nas vozes da placa. A tabela de implementação marca ausência de sensibilidade de velocidade. O preset 0 facilita a edição com velocidades variáveis, mapeamento GM e canais extras 5 e 6 para o teclado. Os presets 1 a 4 reproduzem o roteamento do aparelho, com CC opcionais e velocidade fixa. O relógio funciona na transmissão, separadamente do arquivo MIDI.

**Mapa da bateria física, canal 10.** Bumbo 36, aro 37, caixa 38, palmas 39, surdo 41, chimbal fechado 42, tom grave 45, chimbal aberto 46, tom agudo 48, prato 49, pandeirola 54, conga aguda abafada 62, maracas 70 e claves 75. Os números são identificadores de instrumentos de percussão, independentes da tabela de frequências melódicas.

## 7. Como os modelos mudaram

A [cronologia da Suzuki](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/) foi confrontada com as fichas técnicas do arquivo Omnichord Heaven. Há divergências que afetam a escolha de uma emulação histórica.

- **PC-27, Tronichord ou Portachord.** Precursor do OM-27, com harpa de quatro oitavas. A cronologia da Suzuki registra 45 acordes.
- **[OM-27, 1981](https://www.omnichord-heaven.com/models/om27.html).** Uma harpa, sustain variável e 27 acordes. Seis ritmos, rock, valsa, slow rock, latino, foxtrote e swing. Há versões iniciais de placa metálica e posteriores de membrana.
- **[OM-36 e OM-84, 1984](https://www.omnichord-heaven.com/models/om36-84.html).** O System One tem uma harpa. O System Two mistura duas e acrescenta teclado, memória de acordes e transposição. A ficha histórica descreve 84 acordes na versão de produção do OM-36, embora o plano inicial previsse 36. Ritmos de rock 1 e 2, disco, latino, country, marcha, tango, blues, swing e valsa.
- **[OM-100 e OM-200M, 1989](https://www.omnichord-heaven.com/models/om100-200m.html).** Violão, piano, banjo, órgão jazz, flauta, órgão, sinos, metais, vibrafone e sintetizador. A ficha individual distingue 36 acordes no OM-100 e 84 no OM-200M. A cronologia geral agrupa a dupla sob 84. O 200M tem saída MIDI, memória, transposição e teclado. A bossa nova aparece na lista rítmica no lugar do tango.
- **[OM-150 e OM-250M, 1993](https://www.omnichord-heaven.com/models/om150-250m.html).** Som Omnichord, violão, harpa, banjo, cordas, piano, órgão, celesta, marimba e tambor de aço. Os dois oferecem 84 acordes. O 250M acrescenta teclado, memória, transposição e MIDI. A ficha separa bossa nova como ritmo. A página histórica da Suzuki também a coloca na lista de vozes. Adotamos a ficha individual de dez sons.
- **[OM-300, 1996](https://www.omnichord-heaven.com/models/om300.html).** Dez famílias de timbre como as da dupla anterior, 84 acordes e MIDI. O repertório rítmico dessa geração inclui três rocks, marcha, jazz, country, bluegrass, bossa nova, samba e valsa.
- **QC-1 Qchord, 1999.** Ramo digital com cartuchos e banco de 100 timbres GM segundo a cronologia da Suzuki. É um produto distinto da linha OM. O banco do QC-1 fica fora do sintetizador.
- **[OM-108, 2024](https://suzukimusic-global.com/products_single.php?parent_cate_cd=3&products_cate_cd=34&products_cd=321).** Retorno da linha, combinação de geração analógica e digital, acordes sus4 e add9, teclado, bateria tocável e dez pares de vozes. É a paleta implementada aqui.

## 8. Para calibrar com um aparelho real

Grave a saída de linha com ganho fixo, sem efeitos, a 48 ou 96 kHz e 24 bits. Anote modelo, voz, afinação e posição dos controles. Isole Main e Sub. Toque notas individuais em registros grave, médio e agudo, mantendo o contato e depois soltando. Repita com sustain mínimo, médio e máximo. Compare a frequência fundamental, a razão dos parciais, o ataque até 90% do pico, o tempo para cair 20 dB e a velocidade de modulação. Para auditar a distribuição da placa, capture também o canal MIDI 1, em especial para add9. Até essa calibração, os valores do programa são referências de produção.
