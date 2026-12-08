# Site do Tabula

Páginas estáticas em HTML e CSS, sem etapa de build. O único JavaScript é o do botão de tema; sem ele, o site funciona igual, só que sempre no tema claro. Os links são relativos, então o site funciona em qualquer endereço: num domínio próprio, numa subpasta ou aberto direto do disco.

- `index.html`: página principal, em português.
- `documentacao.html`: instalação, laboratório, Central da Escola, atualizações e como o Tabula é feito.
- `en.html`: resumo em inglês.
- `primeira-aula.html` e `plano-*.html`: o guia "Primeira aula com o Tabula" e os três planos de aula. Não edite essas páginas: elas são geradas a partir de `docs/professores/` (veja abaixo).
- `assets/css/site.css`: o único estilo. As cores vêm de `design/tokens.yaml`.
- `assets/js/tema.js`: o botão de tema no topo. O site abre no tema claro; quem escolhe o escuro tem a escolha guardada no próprio navegador (`localStorage`), sem enviar nada a lugar nenhum.
- `assets/fonts/`: Inter (regular, seminegrito e negrito), só com os caracteres latinos, sob a [SIL Open Font License 1.1](assets/fonts/OFL.txt).
- `assets/img/`: logo e capturas de tela.

O site não usa cookies, rastreadores, contadores de visitas nem arquivos de outros sites. A verificação abaixo falha se uma página passar a carregar algo de fora.

## Ligar o download

Enquanto não há arquivo para baixar, as páginas mostram "Acompanhe o lançamento". Quando a imagem, o `SHA256SUMS` e o arquivo torrent estiverem em <https://downloads.tabula-os.org/> e no espelho do SourceForge, troque uma linha no começo de `assets/css/site.css`:

```css
.download-aberto {      /* antes */
.download-fechado {     /* depois */
```

Os botões e textos de download das três páginas aparecem juntos. O link principal aponta para a imagem em `https://downloads.tabula-os.org/VERSÃO/`, e o SourceForge (`https://sourceforge.net/projects/tabula-os/files/VERSÃO/`) fica como espelho. A cada versão nova, troque o número da versão nos links de `index.html`, `en.html` e `documentacao.html`.

## Guia e planos de aula do professor

O texto fica só em `docs/professores/`. Depois de mudar um guia ou um plano, gere as páginas de novo:

```bash
python3 tools/gerar-site-professores.py
```

As páginas usam o mesmo topo e o mesmo rodapé de `documentacao.html`. Links para outro guia do professor continuam no site; os outros links relativos apontam para o arquivo no GitHub. A verificação abaixo falha se uma página ficar diferente do guia.

## Verificar

```bash
python3 tools/verificar-site.py
```

Roda também em `tools/lint.sh`. Confere se as tags estão bem fechadas, a ordem dos títulos, o texto alternativo das imagens, os links internos e as âncoras, as cópias das cores contra `design/tokens.yaml` e o contraste dos pares de cor que o site usa.

Para ver o site no navegador:

```bash
python3 -m http.server --directory site 8000
```

## Capturas de tela

Todas são do sistema de verdade, na ISO 0.3.0-alpha.1 em desenvolvimento, numa máquina virtual com 2 GB de memória e tela de 1280x800, iniciada como em `tests/vm/boot_test.py kernel` (sessões infantil, fundamental e adulto). O desenho no Tux Paint foi feito na hora, com o mouse da máquina virtual.

| Arquivo | O que mostra |
|---|---|
| `infantil-*` | Lançador do modo Infantil |
| `gcompris-*` | GCompris, atividades de números, na conta do Fundamental |
| `desenho-*` | Tux Paint na área de trabalho do Fundamental |
| `programar-*` | Bloco PROGRAMAR (labirintos do GCompris) no modo Infantil |
| `central-*`, `filtro-*` | Central da Escola na conta do adulto, recortada na janela |

Cada imagem tem uma versão WebP grande, uma WebP pequena e uma PNG pequena para navegadores antigos. Para trocar uma captura, gere as três com o ImageMagick:

```bash
magick tela.png -strip -quality 82 -define webp:method=6 assets/img/nome-1280.webp
magick tela.png -strip -resize 640x -quality 82 -define webp:method=6 assets/img/nome-640.webp
magick tela.png -strip -resize 640x -colors 128 PNG8:assets/img/nome-640.png
```

## Publicar

`.github/workflows/site.yml` confere e publica a pasta `site/`. Ele só roda à mão, na aba Actions, e pede que você digite "publicar" para confirmar.
