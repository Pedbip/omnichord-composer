# Compor com Omnichord Composer

Para pedidos sobre som, acordes ou composição neste repositório, leia [a skill](skills/omnichord-composer/SKILL.md). A fonte de referência é `skills/omnichord-composer/`. As cópias registradas pelos instaladores servem para descoberta.

## Do pedido ao arquivo

1. Extraia duração, clima, mudanças de cena e espaço para voz. Quando um detalhe ficar em aberto, escolha-o e mencione a decisão na entrega. Use o idioma do pedido.
2. Se faltar `.venv-omnichord`, execute `python preparar.py` na raiz. A primeira instalação baixa dependências. Não precisa registrar nada no diretório pessoal para usar este projeto.
3. Escreva a música no JSON. Consulte [partitura](skills/omnichord-composer/references/partitura.md) e [painel](skills/omnichord-composer/references/painel.md). Comece cada peça original com uma frase própria. Para revisões preserve a partitura de origem. Escolha um nome livre dentro de `saida/`.
4. Renderize com `python compor.py --score saida/cena.json --out saida/cena --mp3`. O arquivo guarda os eventos. A seed controla pequenas variações de execução. Trocar a seed não cria outra composição.
5. Confira os arquivos resultantes e a duração real. Observe a resolução da última nota, os cortes e o pico. Entregue os links do áudio, MIDI e JSON. Ao trabalhar com diálogo, preserve as pausas e mantenha as passadas mais densas longe da fala.

## Como escolher o som

- Para a sonoridade clássica, experimente `omni1`, `sub` em 0.30, uma passada curta, duas notas soltas e uma pausa. Para o som de linha, use `output` igual a `line`. Com `manual` ou `auto` escreva `sweeps` explicitamente.
- Para uma cena nostálgica, use `omni2` com cordas suaves. Para suspense, diminua a densidade no início e guarde uma inversão da passada para o ponto de tensão. Adapte as escolhas à cena.
- Calcule o tempo musical antes de preencher os compassos. Com 8 compassos de 4 tempos em 30 s e 2 s de cauda, o andamento é 68,5714 BPM. Use `seconds` para fixar o tamanho total. Ele não redimensiona as notas.
- A síntese é uma aproximação. Se houver notas isoladas próprias, consulte a calibração no manual do painel. Não afirme ter medido um aparelho físico sem essas gravações.
- Use `--dry-midi` para verificar a transmissão sem tocar em um dispositivo. Reserve `--port` para uma saída solicitada explicitamente.

Para testar uma mudança no motor, use `python preparar.py --testar`. O teste verifica os acordes, a placa, as frequências, a bateria, os modos e o roteamento MIDI e gera uma peça curta em `saida/teste/`.
