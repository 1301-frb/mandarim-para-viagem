# Mandarim para viagem

Guia de 140 frases do dia a dia e 152 palavras de vocabulário para usar na China, em português, inglês, caracteres chineses e pinyin, com áudio normal e lento.

**Para usar:** abra o `index.html`. Ele é um arquivo único, com os áudios dentro, e funciona sem internet. No celular, abra a [página publicada](https://1301-frb.github.io/mandarim-para-viagem/) e toque em **Instalar no celular**, ou baixe o arquivo e abra com o Chrome.

## Mudar ou acrescentar frases

- `src/frases.txt`: as frases, uma por linha
- `src/significados.txt`: o que significa cada palavra das frases
- `src/vocabulario.txt`: as palavras, com a formação de cada uma
- `src/pronuncia.py`: transforma o pinyin na leitura em português
- `src/pagina.html`: o visual da página
- `audio/`: `001-n.mp3` é a frase 1 em ritmo normal e `001-l.mp3` é a lenta; `v001` é a palavra 1 e `p-wo3` é o card wǒ
- `src/gerar_audio.py`: gera os áudios que faltam
- `python src/montar.py`: junta tudo de novo no `index.html`

Os áudios seguem a ordem das listas, então acrescente itens novos no fim do arquivo ou renumere os mp3.

A voz é sintética, feita com o modelo aberto [Kokoro v1.1-zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) (Apache 2.0).
