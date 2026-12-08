# Acessibilidade

O Tabula tem recursos para quem não enxerga, enxerga pouco, tem dislexia ou não consegue usar o teclado comum:

- **Leitor de tela**: o Orca lê em voz alta o que aparece na tela e o que você digita, com a voz Letícia, em português, que funciona sem internet.
- **Teclado virtual**: um teclado na tela, para digitar com o mouse ou tocando na tela.
- **Alto contraste**: letras pretas sobre fundo branco, com bordas fortes.
- **Texto maior**: letras, cursor do mouse e títulos das janelas maiores.
- **Letra para dislexia**: menus e janelas com a letra OpenDyslexic.
- **Libras**: o Firefox traz a extensão VLibras, que traduz textos para a Libras.

## Como ligar e desligar

A tecla Super é a que tem o logotipo do Windows.

- **Na tela de entrada** (onde se escolhe a conta): Super+Alt+S liga e desliga o leitor de tela. O menu Acessibilidade, no ícone de pessoa no alto da tela (ou com a tecla F10), tem Leitor de Tela, Teclado Virtual e Alto Contraste. Ctrl+H liga e desliga o alto contraste. Com ele ligado, a seta do botão de entrar quase não aparece, mas o botão funciona: clique nele ou aperte Enter.
- **Na área de trabalho**: Super+Alt+S ou Ctrl+Super+Enter para o leitor de tela, Ctrl+Super+O para o teclado virtual, Super+Alt+C para o alto contraste e Super+Alt+T para o texto maior. No menu, procure "Leitor de tela", "Teclado virtual", "Alto contraste", "Texto maior" ou "Letra para dislexia".
- **Na conta das crianças pequenas**: Super+Alt+S liga e desliga o leitor de tela, sem senha, e um aviso na tela diz se ele ligou ou desligou, mesmo com um jogo aberto ou com o teclado virtual ligado. Os outros recursos ficam no botão ACESSIBILIDADE, no alto da tela, à direita, que pede a senha de um adulto. Na janela da senha, o leitor de tela lê o título e o campo da senha, mas não lê a mensagem da janela nem avisa quando a senha está errada.
- **Pelo pendrive**: no menu que aparece ao ligar o computador, escolha "Experimentar o Tabula com acessibilidade" (tecla A). O leitor de tela, o alto contraste e o texto maior já começam ligados. Quem não enxerga o menu pode esperar a área de trabalho aparecer, um ou dois minutos depois, e apertar Super+Alt+S.

O leitor de tela começa a falar alguns segundos depois de ligado. Se o Firefox já estava aberto, feche e abra de novo para ele ser lido. Programas que já estavam abertos também podem precisar ser abertos de novo para mudar de cor.

## Por quanto tempo vale

- **Atalhos, menu e o atalho do Infantil**: valem até sair da conta.
- **Para uma conta, sempre**: na Central da Escola, abra Acessibilidade e ligue o que a conta precisa. O botão ACESSIBILIDADE do Infantil, com a senha de um adulto, também guarda a escolha. Vale a partir da próxima entrada, inclusive nas contas do laboratório, que voltam ao estado original a cada entrada.
- **Na tela de entrada**: o leitor de tela e o teclado virtual ligados ali continuam ligados depois que alguém entra, em qualquer conta deste computador, até alguém desligar na tela de entrada ou na Central da Escola. O alto contraste da tela de entrada vale só para ela: depois de entrar, use Super+Alt+C. Na conta das crianças pequenas, use o botão ACESSIBILIDADE.
- **Na instalação**: se o leitor de tela estava ligado enquanto você instalava, o computador instalado começa com ele ligado na tela de entrada e, por isso, em todas as contas. Quem instalou pela opção "com acessibilidade" também encontra o alto contraste ligado na tela de entrada.
- **Pendrive de laboratório**: ele instala sem tela e sem voz. Depois, ligue os recursos na tela de entrada de cada computador ou, para uma conta, na Central da Escola.

## Leitor de tela

O Orca lê menus, janelas, o Firefox, o LibreOffice e a Central da Escola. No GCompris ele lê pouco, e o Tux Paint não é lido. Ele precisa de caixas de som ou fones de ouvido. Em computadores com 2 GB de memória, ele funciona bem nas contas das crianças e dos estudantes; na conta de adulto, com vários programas abertos, o computador pode ficar lento.

As preferências do próprio Orca (velocidade da fala, pontuação e outras), que se ajustam com Insert+Espaço, ficam na conta. Nas contas do laboratório elas voltam ao padrão a cada entrada. Para guardar, ajuste o Orca uma vez nessa conta e salve o modelo dela com `sudo tabula-laboratorio-restaurar --salvar-modelo CONTA`.

### O computador começou a falar sozinho

Alguém ligou o leitor de tela na tela de entrada, e ele continua ligado em todas as contas deste computador.

- Na tela de entrada, aperte Super+Alt+S para desligar de vez.
- Se o computador entra direto numa conta, sem mostrar a tela de entrada, saia da conta para chegar nela. Na conta das crianças pequenas, use o botão SAIR, que pede a senha de um adulto.
- Ou abra a Central da Escola, página Acessibilidade, e use "Desligar na tela de entrada".

Dentro da conta, Super+Alt+S desliga só até a próxima entrada. Na conta das crianças pequenas, um aviso na tela diz quando o atalho ligou ou desligou o leitor.

## Teclado virtual

O teclado virtual segue o teclado ABNT2. Ele tem ç, acentos e a tecla de \\ e |. A tecla de / e ? ao lado do Shift da direita não aparece: use AltGr+Q para / e AltGr+W para ?.

Na conta das crianças pequenas, o teclado fica preso na parte de baixo da tela e não pode ser fechado por engano: ele não tem as teclas de esconder e de mover. O GCompris e o Tux Paint mostram o seu próprio teclado (no Tux Paint, na ferramenta de texto). Enquanto um dos dois está aberto, o teclado virtual se esconde, porque cobriria os botões de baixo do jogo. Ele volta quando o jogo fecha. Para trazê-lo antes, clique no ícone pequeno de teclado, no alto da tela, à esquerda.

## Ver melhor

- O alto contraste usa o tema de alto contraste do próprio sistema, o mesmo da tela de entrada. O Firefox e o LibreOffice seguem esse tema, e as páginas do Firefox também mudam de cor. GCompris e Tux Paint não mudam.
- O texto maior deixa as letras cerca de 25% maiores, além do cursor do mouse e dos títulos das janelas.
- A letra para dislexia muda a letra dos menus e das janelas. Páginas da internet e documentos continuam com a letra deles. No GCompris, a letra se escolhe nas configurações do próprio GCompris. Na conta das crianças pequenas, ela muda só a letra da tela com os aplicativos, e os títulos das janelas continuam iguais.

Quando você desliga um desses recursos, a aparência que a conta tinha antes volta.

Para ver um pedaço da tela de perto, segure a tecla Alt e gire a roda do mouse. Gire para o outro lado para voltar. Isso não funciona na conta das crianças pequenas.

## Libras (VLibras)

O Firefox vem com a extensão VLibras, do governo federal, que traduz textos do português para a Libras com um avatar 3D. Clique no botão do VLibras na barra do Firefox, ou selecione um texto e use o botão direito do mouse.

O VLibras precisa de internet. O texto que você escolher para traduzir vai para o serviço VLibras (vlibras.gov.br), que devolve a tradução. Se você avaliar uma tradução, o texto e a tradução também vão para lá. A extensão não manda estatísticas de uso e não identifica quem usa: só o texto escolhido sai do computador, e só quando você pede.

Alguns sites do governo têm o seu próprio botão do VLibras na página. Esse botão é do site, não do Tabula, e pode mandar estatísticas de uso para o serviço PostHog.

O aplicativo VLibras para computador não funciona mais nas versões atuais do Linux, por isso o Tabula usa a extensão do Firefox.

## O que no Tabula não é software livre

Quase tudo no Tabula é software livre. As exceções são estas:

- Firmwares, os programas que alguns componentes do computador (placas de rede sem fio, de vídeo e outros) precisam para funcionar. Eles vêm da parte "non-free-firmware" do Debian, como no instalador oficial do Debian. O firmware de algumas placas sem fio antigas da Broadcom não vem mais no Tabula, porque as regras do fabricante não deixam claro se ele pode ser distribuído. Os computadores instalados com a versão 0.2 continuam com ele. O guia [Instalar o Tabula](instalar.md#depois-de-instalar) mostra como instalá-lo.
- A voz Letícia do leitor de tela.
- O avatar 3D do VLibras, feito com o motor Unity, que não é livre. Ele vem dentro da extensão, do jeito que a loja da Mozilla distribui. O resto do VLibras é software livre (LGPL 3.0).

### Por que a voz Letícia vem da parte "non-free" do Debian

A voz pode ser copiada e distribuída por qualquer pessoa: a licença é a CC BY-SA 4.0, de Olga Yakovleva e Fernando H. F. Botelho. O Debian a coloca na parte "non-free" porque os arquivos e os programas usados para treinar a voz não estão disponíveis, e assim ninguém consegue refazê-la do começo. O programa que faz a voz funcionar (RHVoice) é livre (GPL), mas o Debian o distribui junto com as vozes, também em "non-free".

O Debian tem uma voz livre que fala português, o eSpeak NG, mas ela soa robótica e cansa quem ouve o leitor de tela o dia todo. Para o Tabula, uma pessoa cega conseguir usar o computador desde o primeiro dia pesa mais. Por isso o Tabula traz a Letícia e nada mais da parte "non-free". O computador só aceita quatro pacotes de lá: rhvoice-brazilian-portuguese, speech-dispatcher-rhvoice, librhvoice-core10 e librhvoice-audio2. A regra fica em /etc/apt/preferences.d/tabula-voz.pref.

Para não usar a Letícia, remova a voz com `sudo apt remove rhvoice-brazilian-portuguese speech-dispatcher-rhvoice`. O leitor de tela continua falando, com a voz eSpeak NG.

Se você precisa de outro pacote da parte "non-free" (por exemplo, o driver da NVIDIA), crie um arquivo em /etc/apt/preferences.d/ que libere esse pacote, como o arquivo do Tabula faz com a voz. Um pacote "non-free" que você já tinha instalado antes também deixa de receber atualizações até ser liberado assim. Se você também colocar "non-free" em /etc/apt/sources.list.d/debian.sources, o apt avisa que a lista foi configurada duas vezes. O aviso não atrapalha.

### Tirar o VLibras

`sudo apt remove tabula-vlibras` impede que o VLibras seja instalado em contas novas. Nas contas que já o têm, ele continua, e cada pessoa pode desativá-lo em Extensões e temas (about:addons). Para tirar de todas as contas, troque também `normal_installed` por `blocked` no arquivo /etc/firefox-esr/policies/policies.json.

## Créditos

A voz Letícia é de Olga Yakovleva e Fernando H. F. Botelho (CC BY-SA 4.0). A letra OpenDyslexic é de Abbie Gonzalez (CC BY 3.0 e licença Bitstream Vera).
