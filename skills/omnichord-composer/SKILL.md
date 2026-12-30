---
name: omnichord-composer
description: Componha, edite e renderize trilhas originais com sonoridade de Suzuki Omnichord em Python local, com partitura JSON, WAV, MIDI e MP3. Use para harpa eletrônica com strumplate, Omni 1/2, demonstrações de timbres e consultas de notas ou afinação do OM-108.
---

# Omnichord Composer • v2

Para modos do painel, kits, timbres antigos, envio MIDI ou medição de notas isoladas, consulte [Painel e calibração](references/painel.md). Para priorizar a proximidade com o aparelho, use saída line e um modo do painel. A calibração física depende de notas gravadas.

Para criar uma peça, escreva uma partitura em JSON na pasta de entrega e use `scripts/omni.py`. Comece por [partitura](references/partitura.md) e consulte [o exemplo autoral](assets/vagalumes.json) para ver como combinar gestos. Escreva material novo a cada encomenda, salvo quando o pedido for revisar uma peça existente. A seed varia a execução, a composição fica nas mãos de quem escreve o JSON.

- Defina duração, clima, pontos de corte e espaço para a fala. Se faltarem detalhes, escolha um arco musical e informe as escolhas na entrega.
- Para o caráter clássico, comece com `omni1` e dose `sub`. Alterne passadas curtas, uma nota solta e silêncio. Guarde a passada larga para uma mudança de cena. Use `omni2` para abrir espaço harmônico com cordas.
- Para consultar timbres, limites do instrumento ou frequências, leia [pesquisa](references/omnichord.md). A síntese é uma interpretação. O guia distingue comportamento documentado e aproximações.
- Use Python 3.10+ com os pacotes de `scripts/requirements.txt`. Procure primeiro o ambiente `.venv-omnichord` no projeto. Se necessário, crie um ambiente virtual local e instale com `python -m pip install -r "<skill>/scripts/requirements.txt"` usando o Python desse ambiente.
- Execute com o caminho da skill no lugar de `<skill>`. O diretório de saída será criado. Escolha um nome livre para preservar versões anteriores.

```sh
python "<skill>/scripts/omni.py" --score cena.json --out audio/cena --mp3
python "<skill>/scripts/omni.py" --demo --out audio/timbres --mp3
python "<skill>/scripts/omni.py" --tables --out tabelas
python "<skill>/scripts/verificar.py" auditoria
```

Confira duração, canais, pico e fim da cauda. Ouça a passagem de maior densidade e o desfecho se houver reprodução. Entregue o áudio, o MIDI para edição e o JSON quando pertinente. O MIDI usa programas GM aproximados e não carrega o timbre do WAV.
