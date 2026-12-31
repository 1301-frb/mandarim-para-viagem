# Mandarim para viagem

Guia de mandarim para usar na China: 140 frases do dia a dia, 409 palavras e expressões de vocabulário organizadas por assunto e por classe, numerais com uma ferramenta para montar qualquer número, seis histórias em presente, passado e futuro, formas dos verbos, 273 ideogramas com desenhos para lembrar, dez conversas em que você escolhe a resposta, 23 mapas mentais com fotos e uma revisão diária. Tudo em português, inglês, caracteres chineses e pinyin, com áudio normal e lento.

**Para usar:** abra o `index.html`. Ele é um arquivo único, com os áudios dentro, e funciona sem internet. No celular, abra a [página publicada](https://1301-frb.github.io/mandarim-para-viagem/) e toque em **Instalar no celular**, ou baixe o arquivo e abra com o Chrome.

## Mudar ou acrescentar frases

- `src/frases.txt`: as frases, uma por linha
- `src/significados.txt`: o que significa cada palavra das frases
- `src/vocabulario.txt`: as palavras, com a formação de cada uma
- `src/situacoes.txt`: as conversas, com as respostas e para onde cada uma leva
- `src/historias.txt`: as histórias, com cada frase nos três tempos
- `versao.json`: gerado pelo `montar.py`; o app compara com ele para saber se há versão nova
- `src/temas.txt`: a organização da guia Vocabulário (numerais, assuntos e classes), com as formas dos verbos e adjetivos
- `src/caracteres.txt`: de onde vem cada caractere
- `src/ideogramas.txt`: os ideogramas e as peças de cada desenho, que `src/desenho.py` transforma em SVG por cima dos traços de `src/tracos.json`
- `src/figuras.txt`: as figuras que se repetem nos desenhos, como sol, casa e mão
- `src/mapas.txt`: os mapas mentais
- `src/fotos.json` e `fotos/`: as fotos dos mapas, com autor, origem e licença
- `src/novidades.txt`: a versão mostrada no topo e o que mudou
- `src/pronuncia.py`: transforma o pinyin na leitura em português
- `src/pagina.html`: o visual da página
- `audio/`: (os nomes com `p-`, `v` e `g-` só têm o normal; a página faz o lento) `001-n.mp3` é a frase 1 em ritmo normal e `001-l.mp3` é a lenta; `v001` é a palavra 1, `p-wo3` é o card wǒ, `g-…` é uma frase das histórias ou dos exemplos, `n-…` é um pedaço de número que a página emenda, `s-…` é uma resposta das conversas e `a-…` é a outra pessoa
- `src/gerar_audio.py`: gera os áudios que faltam
- `python src/montar.py`: junta tudo de novo no `index.html`

Os áudios seguem a ordem das listas, então acrescente itens novos no fim do arquivo ou renumere os mp3.

A voz é sintética, feita com o modelo aberto [Kokoro v1.1-zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) (Apache 2.0).

A explicação dos caracteres parte do dicionário do [Make Me a Hanzi](https://github.com/skishore/makemeahanzi), revisada à mão.

Os traços em `src/tracos.json` vêm do `graphics.txt` do mesmo projeto, tirado das fontes Arphic PL KaitiM GB e UKai, com a [Arphic Public License](licencas/ARPHICPL.TXT). Aqui ficaram só os caracteres usados e o centro de cada traço, com o eixo vertical invertido.

As fotos vêm do conjunto [Open Images](https://storage.googleapis.com/openimages/web/index.html), com licença [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), e foram recortadas. Os autores estão em `src/fotos.json` e embaixo de cada mapa.
