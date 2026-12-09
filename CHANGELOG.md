# Mudanças

O Tabula segue o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/), e este arquivo segue o formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [0.3.0-alpha.2] - 2026-12-08

Terceira versão de testes, com correções da 0.3.0-alpha.1 e novas leituras na página Extras. Serve para experimentar em computadores e laboratórios de teste, ainda não para uso diário nas escolas. Os computadores com a 0.3.0-alpha.1 recebem esta versão pelas atualizações automáticas.

### Novidades

- Quatro leituras novas na página Extras da Central da Escola, em português e sem precisar de internet depois de instaladas: a Wikipédia com todos os artigos, só com a introdução de cada um (cerca de 1,6 GB); a Vikidia, uma enciclopédia escrita para crianças e adolescentes; o Wikcionário, um dicionário com significados e traduções; e o Wikilivros, com livros didáticos e manuais. A Wikipédia que já existia passa a se chamar "Wikipédia: artigos mais lidos" e, no menu, "Wikipédia (mais lidos)". O Wikilivros não aparece no menu do Fundamental.
- Botão **Baixar todos** na página Extras. Ele instala, um depois do outro, todos os itens da página que ainda não estão instalados, e a senha é pedida uma vez só. Antes de começar, mostra o tamanho de cada item e o total. Se não houver espaço no disco para tudo, nada é baixado, e a Central sugere liberar espaço ou instalar um item de cada vez. Se um item falhar, os outros continuam, e no fim a Central mostra o que ficou de fora e o motivo.
- Na sessão Infantil, as teclas de volume aumentam, diminuem e silenciam o som, até 100%. Uma barra no alto da tela mostra o nível, também sobre jogos em tela cheia.
- O relatório da página **Relatar um problema** informa, para cada uma das últimas dez vezes em que o computador foi ligado, se ele foi desligado normalmente e quantos erros do kernel foram registrados. O texto das mensagens não entra no relatório. Nos computadores instalados a partir desta versão, o relatório informa também a imagem exata usada na instalação.

### Mudanças

- O arquivo /etc/os-release traz o nome e a versão do Tabula. A identificação do Debian (ID, VERSION_ID e VERSION_CODENAME) continua a mesma, para que programas que dependem dela funcionem como antes.
- O sistema passa a forçar a gravação do registro no disco a cada 15 segundos. Quando o computador é desligado no botão de energia, menos registros se perdem.
- O Tabula passa a instalar o pacote powermgmt-base. Com ele, as atualizações automáticas param entre um pacote e outro quando o notebook passa a funcionar na bateria.

### Correções

- Os grupos de programas da página Extras não podiam ser instalados pela Central da Escola: com o sistema em português, a Central sempre dizia que o grupo "ainda não está no repositório do Tabula". Agora eles são instalados normalmente.
- Depois de uma atualização do Tabula, as leituras dos Extras deixavam de abrir até o computador ser reiniciado. Agora elas continuam abrindo logo depois da atualização.
- No modo laboratório, a pasta pessoal de cada conta compartilhada, inclusive "Meus Trabalhos", ficava aberta para leitura pelas outras contas do computador. Agora só a própria conta tem acesso. Na atualização, as pastas que ficaram abertas são fechadas, também nos computadores que voltaram para o modo casa.
- Os modelos das contas de laboratório salvos pela Central da Escola passavam a pertencer à própria conta, que podia alterá-los. Agora eles pertencem ao administrador. Quem salvou um modelo antes desta versão pode salvá-lo de novo a partir de uma área de trabalho organizada.
- Uma conta compartilhada podia trocar a pasta "Meus Trabalhos" por um atalho e, na troca de modo seguinte feita pela Central, receber a posse da pasta para onde o atalho apontava. Agora a pasta é criada com as permissões da própria conta.
- Quando uma conta do laboratório entrava de novo logo depois de sair, serviços da sessão anterior desfaziam ajustes da nova entrada: o teclado na tela da Educação Infantil podia abrir pequeno e solto no canto da tela, e o ícone do Firefox na área de trabalho podia pedir confirmação para abrir. Agora esses serviços são encerrados antes da restauração, e um ícone do Firefox que ficou pedindo confirmação é corrigido na entrada seguinte.
- Um modelo de laboratório salvo depois que o Firefox foi fechado à força, por queda de energia ou sessão encerrada, ou enquanto ele estava aberto, guardava a sessão do Firefox. A cada entrada, o Firefox reabria as páginas de quem arrumou a conta ou abria em "Houve um problema ao restaurar suas páginas". Agora o modelo não guarda a sessão do Firefox, e um modelo salvo antes desta versão não a traz mais de volta. Com isso, as abas abertas ou fixadas no Firefox deixam de fazer parte do modelo. Para deixar sites à mão dos alunos, use os favoritos.
- O teclado na tela da Educação Infantil abre sempre encaixado na parte de baixo da tela. Abrir o Tux Paint ou o GCompris logo depois de ligar o teclado deixava o teclado por cima do jogo; agora ele se esconde durante o jogo e volta no final.
- As teclas de brilho podiam apagar totalmente a luz de fundo da tela, o que parecia um travamento. O brilho mínimo agora é 10% do máximo, também ao ligar o computador.
- O instalador usava o modo escola quando não recebia a escolha da página "Uso", e o modo escola apaga os arquivos das contas compartilhadas fora de "Meus Trabalhos" a cada entrada. Agora ele usa o modo casa nesse caso, e a página "Resumo" mostra o mesmo uso. Esta correção vale para novas instalações. Num computador instalado com a 0.3.0-alpha.1 para uso em casa, confira em Central da Escola > Contas e modo se o modo é **Casa**.
- O instalador do pendrive de laboratório deixava pacotes da sessão ao vivo no computador instalado. Esta correção vale para novas instalações. Num computador instalado pelo pendrive de laboratório da 0.3.0-alpha.1, esses pacotes podem ser removidos no Terminal com `sudo apt purge live-boot-initramfs-tools live-boot-doc live-config-doc`.

### Testado

- Em máquinas virtuais com a 0.3.0-alpha.1 instalada, nos modos escola e casa: a atualização para esta versão pelas atualizações automáticas, o fechamento das pastas e dos modelos das contas do laboratório, a restauração do laboratório numa entrada feita logo depois de sair, o teclado na tela e as teclas de volume da sessão Infantil e o registro das inicializações no relatório.
- Em máquinas virtuais: a instalação pelo instalador gráfico no modo casa, com as três faixas de idade, e pelo pendrive de laboratório, nos modos escola e casa.
- Em máquinas virtuais: o botão **Baixar todos** e a instalação dos grupos de programas da página Extras.

### Ainda não testado

- As novidades e as correções desta versão em computadores reais, como o brilho mínimo, as teclas de volume da sessão Infantil e o registro das inicializações.
- O uso dos sites depois de entrar numa conta de aluno (Google, Microsoft, gov.br e plataformas estaduais) e o acesso ao Redação Paraná.
- Como o Word mostra um arquivo salvo pelo LibreOffice.
- O Veyon entre dois computadores reais.
- Computadores antigos de escola e computadores com 4 GB de memória e disco rígido.

### Problemas conhecidos

- O sistema pode parar de responder durante o uso em alguns computadores, e a causa ainda está em investigação. Se acontecer, segure o botão de energia, ligue o computador de novo e salve o relatório da página **Relatar um problema**, que mostra se o computador foi desligado sem encerrar o sistema.
- Os demais problemas conhecidos da 0.3.0-alpha.1 continuam valendo.

## [0.3.0-alpha.1] - 2026-12-08

Segunda versão de testes. Serve para experimentar em computadores e laboratórios de teste, ainda não para uso diário nas escolas.

### Novidades

- O projeto tem um endereço de contato, contato@pospor.com, para quem não usa o GitHub. A página **Relatar um problema** da Central da Escola mostra esse endereço abaixo de quem cuida do computador, e falhas de segurança têm instruções próprias em [SECURITY.md](SECURITY.md).
- Guia [Se algo der errado](docs/se-algo-der-errado.md), com o que fazer quando o computador fica sem internet, um site não abre, a senha do adulto foi esquecida, a tela fica preta ou uma atualização é interrompida.
- Página Extras na Central da Escola, com leituras e programas que não vêm no Tabula: a Wikipédia em português sem internet (cerca de 150 MB, servida pelo próprio computador e aberta no Firefox) e grupos de programas para o professor, para criar, para programar e para ciências. Nada é instalado sem o adulto escolher. Na primeira entrada do adulto com internet, uma janela mostra essa lista uma vez. A Wikipédia também pode ser instalada a partir de um arquivo num pendrive. No modo casa, o grupo para o professor não aparece. Se o computador tem pouco espaço no disco ou pouca memória, a página avisa no item que pode pesar, mas deixa instalar.
- A Central da Escola reúne numa janela as tarefas do adulto: modo escola ou casa, criar contas, guardar o modelo do laboratório, ligar e desligar o filtro de sites, acompanhar as atualizações e salvar um relatório para quem ajuda com os computadores. Ela fica no menu da conta do adulto e pede a senha só para mudanças. Se alguém muda algo pelo Terminal com a Central aberta, ela mostra a mudança sem precisar ser fechada e aberta de novo.
- Guia "Primeira aula com o Tabula" para professores, com três planos de aula para a Educação Infantil e o 1º ano: contar com o GCompris, desenhar no Tux Paint e programar o caminho do Tux. Cada plano indica os objetivos da BNCC e da BNCC Computação que trabalha.
- Listas de sites bloqueados e liberados no Filtro de sites da Central da Escola. Elas valem para todas as contas com filtro do computador, e dá para colar o endereço direto do navegador. Buscadores como Google, Bing e Yandex, o YouTube e outros sites que têm busca segura não podem ser liberados, porque isso desligaria a busca segura.
- No modo casa, o filtro de sites pode ser desligado só para uma conta. No modo escola, todas as contas compartilhadas têm filtro, e a escolha feita no modo casa fica guardada.
- Tempo de tela no modo casa: limite diário para as contas das crianças, definido na Central da Escola (timekpr-next). Os avisos dizem em português quanto tempo falta, como "Faltam 0 horas, 4 minutos e 59 segundos", cabem numa linha, ficam 10 segundos na tela e não se acumulam. O relógio do computador passa a ser acertado pela internet.
- Nas contas do Fundamental e do Médio, o Firefox abre numa página inicial do Tabula, que funciona sem internet. Essas contas não podem trocar a página inicial, e nem elas nem a conta das crianças pequenas abrem as configurações avançadas (about:config). A conta do adulto continua sem travas.
- Leitor de tela Orca com a voz brasileira Letícia, que funciona sem internet. Super+Alt+S liga e desliga na tela de entrada e em todas as contas, e o menu do pendrive tem a opção "Experimentar o Tabula com acessibilidade". Se o leitor de tela estava ligado durante a instalação, o computador instalado começa com ele ligado na tela de entrada e, por isso, em todas as contas.
- Teclado virtual, alto contraste, texto maior e letra para dislexia, com atalhos parecidos com os do Windows. O Firefox e o LibreOffice seguem o alto contraste. No modo Infantil, o teclado virtual se esconde enquanto o GCompris ou o Tux Paint está aberto, porque os dois mostram o seu próprio teclado. Também no modo Infantil, a letra para dislexia vale para o lançador, e os títulos das janelas continuam na letra bastão (Andika), a que a criança está aprendendo a ler.
- Página Acessibilidade na Central da Escola: o adulto escolhe o que cada conta liga sozinha ao entrar, e a escolha continua valendo no modo laboratório. No modo Infantil, o botão ACESSIBILIDADE faz o mesmo com a senha de um adulto.
- O Firefox vem com a extensão VLibras, que traduz textos para a Libras. Ela precisa de internet e manda só o texto escolhido para o serviço VLibras do governo.

### Mudanças

- O instalador guarda o registro da instalação no computador instalado, em /var/log/calamares.log, que só o administrador lê. Ele ajuda a entender uma instalação que deu errado.
- O Firefox aparece na área de trabalho das contas, menos na das crianças pequenas, que não tem área de trabalho. Quem apagar o ícone não recebe outro.
- Imagens abrem no Ristretto e textos simples no Mousepad. Em Aplicativos padrão, o navegador aparece como Firefox ESR e o terminal como o do Xfce. Antes, imagens abriam no Firefox, textos no LibreOffice Writer, e os aplicativos padrão apareciam como "Navegador do Debian" e "Emulador de terminal do Debian".
- Na tela de entrada, cada conta mostra um ícone na cor da sua faixa de idade: uma estrela para as crianças pequenas, um lápis para o Fundamental, um livro para o Médio e o traço do Tabula para o adulto. Antes, algumas contas mostravam o logotipo do Xfce e outras só um círculo branco.
- A tecla Windows abre o menu Iniciar, como no Windows. Os atalhos com ela, como Super+Alt+S para o leitor de tela, continuam funcionando.
- O terminal agora é o do Xfce, com as cores do Tabula, e aparece no menu como "Terminal". Antes, o menu tinha dois itens, "Emulador de terminal" e "Zutty", que abriam o mesmo programa simples.
- O visual ficou mais neutro, com uma só cor de destaque: o azul-ardósia do Tabula. Seleções, pastas, controles deslizantes, o botão Iniciar, o menu de inicialização e o instalador deixaram o laranja, que agora aparece só no logotipo e nos papéis de parede.
- O sistema usa um só programa de bloqueio de tela, o do Xfce. Antes, dois programas podiam bloquear a tela, cada um com uma tela diferente.
- As contas sem senha, das crianças e dos alunos, não bloqueiam mais a tela quando o computador fica parado. Nessas contas, as opções de bloqueio aparecem travadas nas configurações, porque uma tela bloqueada sem senha não teria como ser aberta. A conta do adulto continua podendo mudá-las.
- O pendrive do Tabula se identifica como Tabula, e não mais como Debian.
- Os computadores com Tabula recebem pela internet as correções dos pacotes do próprio Tabula, e não só as do Debian. Cada versão tem sua linha de correções: um computador na 0.3 só passa para a 0.4 quando alguém decide atualizar.
- O filtro de sites desligado continua desligado depois de reiniciar o computador.
- O GCompris abre direto nas atividades, sem a janela de boas-vindas e sem perguntar se deve baixar vozes. Antes, essas perguntas, que uma criança pequena não sabe responder, voltavam a cada aula nos computadores de laboratório.
- Se o repositório do Tabula sair do ar, os computadores continuam recebendo as atualizações de segurança do Debian.
- Na nova aba do Firefox, as contas das crianças e dos alunos não mostram atalhos de sites (os atalhos padrão incluem o Reddit), e nenhuma conta mostra notícias ou conteúdo patrocinado.
- O menu e a janela de Configurações das contas do Fundamental e do Médio não mostram mais as ferramentas de controle remoto (Veyon e X11VNC) nem as configurações que valem para o computador todo, como rede, impressoras, perfis de cor e tela de entrada. Elas continuam na conta do adulto.
- O lançador do modo Infantil começa com o foco no primeiro aplicativo, mostra quais aplicativos estão abertos sem depender de cor e cabe em telas de 1024x768 com quatro aplicativos. Quando os blocos não cabem na tela, por exemplo com cinco ou mais aplicativos ou com o texto maior ligado, eles diminuem um pouco, e a criança vê todos sem rolar a tela. Com o teclado virtual preso embaixo da tela, os blocos ficam acima dele, e a última fileira não fica mais escondida atrás do teclado.
- No modo casa, o Veyon fica desligado, e ninguém vê a tela do computador da família por ele. Um computador de aluno que passa para o modo casa desliga o Veyon e apaga a chave do professor. Para ligar de novo no modo escola, é preciso importar a chave outra vez. No modo casa, o Veyon também some do menu e da Central da Escola, inclusive na conta do adulto.
- Na página "Contas" do instalador, um clique marca uma faixa de idade e outro clique desmarca, sem precisar segurar Ctrl. A lista ficou maior, e cada faixa mostra uma imagem de como é a conta dela.
- A página "Usuários" do instalador não tem mais a opção de entrar automaticamente. Quem decide isso são as contas compartilhadas: se só uma faixa de idade foi marcada, a conta dela entra sozinha.
- A página "Resumo" do instalador mostra todas as escolhas antes de a instalação começar: o uso do computador, as contas que vão ser criadas, se uma delas entra sozinha, a conta do adulto e o nome do computador. O teclado aparece com o nome em português. O disco que vai ser apagado fica em destaque, e os passos de particionamento aparecem em letra menor, abaixo dele. As barras com o disco antes e depois saíram da página.
- A imagem do Tabula não traz mais o firmware de algumas placas de Wi-Fi antigas da Broadcom, porque as regras do fabricante não deixam claro se ele pode ser distribuído. Nesses computadores, o Wi-Fi não funciona ao experimentar pelo pendrive. Depois de instalar, dá para instalar o firmware com um cabo de rede ligado. Veja [Instalar o Tabula](docs/instalar.md#depois-de-instalar).
- Nas contas das crianças e dos alunos, o Firefox não instala extensões e não deixa mudar o proxy, porque uma extensão de proxy ou VPN, ou um proxy configurado no próprio Firefox, passava por fora do filtro de sites. A VPN do Firefox fica desligada, e a sincronização com uma conta Mozilla não traz extensões. O VLibras continua instalado. A página Extensões e temas dessas contas também não mostra extensões recomendadas nem a busca por outras. Um proxy configurado à mão no Firefox dessas contas deixa de valer: o proxy da escola passa a ser configurado na política Proxy, como explica [Firefox nas contas das crianças e dos alunos](docs/administrar.md#firefox-nas-contas-das-crianças-e-dos-alunos).
- O pendrive de laboratório preparado para o modo casa dá aos computadores os nomes tabula-casa-01, tabula-casa-02 e assim por diante, em vez de tabula-lab. O LEIA-ME desse pendrive fala com a família, sem falar de laboratório, professor ou Veyon. Nos dois modos, o LEIA-ME mostra os nomes que os computadores vão receber, também quando se escolhe outro prefixo.

### Correções

- O filtro de sites saía do ar quando o firewall do computador (nftables) era reiniciado ou recarregado, o que acontece, por exemplo, quando o próprio nftables é atualizado. As contas das crianças e dos alunos ficavam sem filtro até o computador ser reiniciado. Agora o filtro volta sozinho, a não ser que tenha sido desligado na Central da Escola.
- As contas com filtro conseguiam passar por fora do filtro de sites com o DNS sobre QUIC, um jeito de buscar o endereço dos sites que alguns navegadores e aplicativos usam. Agora ele é bloqueado, como o DNS sobre TLS já era.
- Numa rede só com IPv6, as contas com filtro não abriam nenhum site. Agora abrem os sites que têm endereço IPv6.
- Uma conta compartilhada podia deixar programas rodando depois de sair da sessão (com `loginctl enable-linger`). Agora o Tabula não deixa as contas das crianças e dos alunos fazerem isso.
- Alguns textos da área de trabalho e do gerenciador de arquivos estavam em português de Portugal, como "Criar ligação para URL" e "Abrir com outra aplicação". Agora estão em português do Brasil, e o ícone da pasta pessoal na área de trabalho se chama "Pasta pessoal", como no gerenciador de arquivos.
- No gerenciador de arquivos e na área de trabalho, o nome de um item selecionado aparecia em letra escura sobre o azul escuro da seleção, difícil de ler. Agora a seleção é de um azul claro, com a letra escura.
- O gerenciador de arquivos mostrava o tipo dos arquivos em inglês, como "Folder", ou em português de Portugal, como "ficheiro". Agora mostra em português do Brasil, como "Pasta".
- O Veyon tinha cerca de um quarto dos textos em inglês e algumas traduções erradas, como "1% dias" no lugar do número de dias. O Tabula agora traz uma tradução completa em português do Brasil para a versão do Veyon que vem no Debian.
- Na tela de entrada, dava para escolher outra sessão para uma conta compartilhada. Uma criança podia escolher "Sessão do Xfce" na conta das crianças pequenas e entrar na área de trabalho completa, fora do modo Infantil. Agora cada conta compartilhada abre sempre a sua própria sessão, e a tela de entrada não oferece mais a sessão Wayland experimental do Xfce.
- A instalação pelo pendrive de laboratório às vezes não começava e ficava parada na tela de abertura do Tabula. Agora ela começa sempre.
- Um computador instalado pelo pendrive de laboratório no modo casa ficava com o Veyon ligado, e o computador do professor podia ver a tela dele. Agora o Veyon fica desligado no modo casa, também nos computadores que já estavam instalados.
- Os computadores instalados pelo pendrive de laboratório começavam em inglês: a tela de entrada, os nomes das pastas e os ícones da área de trabalho. Agora o sistema instalado começa em português do Brasil.
- Alguns itens do menu, como o Tux Typing, o Thonny e o Veyon, tinham a descrição em inglês. Agora o menu está todo em português.
- Ao clicar com o botão direito na área de trabalho ou numa pasta, aparecia a opção "Open Terminal Here", em inglês. Agora ela se chama "Abrir terminal aqui". Na conta do Fundamental, que não tem terminal no menu, a opção não aparece.
- Nos terminais de texto (Ctrl+Alt+F1 a F6), o pedido de senha aparecia em inglês. Agora ele sai em português, assim como o aviso "Permissão negada" que recusa a entrada de uma conta com limite de tempo de tela.
- No modo Infantil, o Tux Paint não abria. Agora ele abre em tela cheia e guarda os desenhos em Meus Trabalhos > Desenhos.
- Os instaladores colocavam a conta do adulto no grupo audio. Com isso, um programa de som que ficasse aberto na conta do adulto, por exemplo depois de entrar pelo ssh, podia prender a placa de som, e o leitor de tela da tela de entrada e as contas das crianças ficavam mudos. Agora a conta do adulto não entra nesse grupo.
- A marca do Tabula no canto da tela de entrada aparecia cortada na borda de baixo. Agora ela aparece inteira, alinhada com a caixa de entrada.
- A tela de entrada não conseguia ligar o toque para clicar do touchpad, porque faltava o programa xinput. Agora ele vem instalado.
- Durante a instalação, um texto dizia que o computador sempre abriria no modo Infantil. Agora os textos explicam o que acontece: se só uma faixa de idade foi marcada, a conta dela entra sozinha; se mais de uma foi marcada, cada pessoa escolhe a sua na tela de entrada.
- O instalador gráfico deixava o computador com a tela de entrada do Debian, e não a do Tabula. Agora o computador instalado por ele começa com a tela de entrada do Tabula. Num computador já instalado assim, um administrador pode trocar a linha `greeter-session=lightdm-greeter` por `greeter-session=slick-greeter` no arquivo /etc/lightdm/lightdm.conf e reiniciar o computador.
- Dava para passar da página "Contas" do instalador sem marcar nenhuma faixa de idade, e o computador ficava sem contas compartilhadas. Agora o botão "Próximo" só funciona depois de marcar pelo menos uma.
- O instalador deixava criar a conta do adulto sem senha. Agora é preciso digitar uma senha, que pode ser curta e simples, e a opção "Exigir senhas fortes" saiu da página "Usuários".
- A opção de entrar automaticamente, marcada durante a instalação, passava por cima das contas compartilhadas. Agora ela fica desligada quando o computador tem contas compartilhadas.
- O Resumo do instalador mostrava "Configure timezone para 1" e "modelo teclado foi configurado para 1". Agora ele mostra o fuso horário e o modelo de teclado.
- Alguns textos do instalador estavam em português de Portugal ou em inglês, como "Este programa irá fazer-lhe algumas perguntas", "Toggle log" e os nomes dos teclados. Agora estão em português do Brasil, e as cidades do fuso horário aparecem com acento, como São Paulo e Belém.
- No instalador, o botão "Sobre" quase não aparecia na barra lateral escura. Agora ele está claro.
- O menu Iniciar mostrava o logotipo do Debian como foto de todas as contas. Agora mostra um ícone de pessoa. Quem escolheu a própria foto continua com ela.
- Os computadores instalados mostravam telas do Debian ao ligar e ao desligar: o fundo azul do menu de inicialização e a tela de carregamento. Agora as duas são do Tabula.

### Testado

- Num notebook Dell Latitude 5590: instalação pelo instalador gráfico apagando o disco, as quatro contas, tela, Wi-Fi, som e tela de carregamento do Tabula.
- Em máquinas virtuais: instalação pelo instalador gráfico e pelo pendrive de laboratório, a Wikipédia sem internet (baixada, aberta pelo menu e intacta depois de cortar a energia logo após a instalação) e a troca da senha do adulto pelo pendrive.
- Em máquinas virtuais instaladas pelo pendrive de laboratório, nos modos escola e casa: o filtro de sites depois de reiniciar o firewall, as travas das contas compartilhadas (bloqueio de tela, extensões e proxy do Firefox), o lançador infantil com o teclado virtual e a letra para dislexia, a Central mostrando na hora mudanças feitas pelo Terminal e o aviso do tempo de tela.
- Na conta do Fundamental, com o filtro de sites, abrem as páginas de entrada do Google Classroom e do Google Docs, do Microsoft 365, do WhatsApp Web, do gov.br, da Secretaria da Educação do Paraná, da Sala do Futuro de São Paulo, da Khan Academy e do YouTube (em modo restrito).
- 44 arquivos .docx feitos no Word, abertos e salvos de novo no LibreOffice do Tabula: todos mantêm o número de páginas, e comentários, alterações marcadas, notas de rodapé, equações e tabelas com células mescladas continuam no arquivo.

### Ainda não testado

- O uso dos sites depois de entrar numa conta de aluno (Google, Microsoft, gov.br e plataformas estaduais) e o acesso ao Redação Paraná.
- Como o Word mostra um arquivo salvo pelo LibreOffice.
- A instalação dos grupos de programas da página Extras, que chegam ao repositório do Tabula junto com esta versão.
- O Veyon entre dois computadores reais.
- Computadores antigos de escola e computadores com 4 GB de memória e disco rígido.

### Problemas conhecidos

- Um site bloqueado pelo AdGuard pode mostrar a página de aviso do AdGuard (às vezes em inglês) ou um alerta de segurança em sites com https. Um site bloqueado pelas listas do computador mostra a página "Servidor não encontrado". Não dá para ter uma página de bloqueio própria em português.
- Numa rede só com IPv6, as contas com filtro só abrem os sites que também têm endereço IPv6. Se a rede informa o servidor DNS por um endereço que começa com fe80, elas não abrem nenhum site.
- As travas do Firefox nas contas compartilhadas evitam mudanças por engano e barram extensões e proxy, mas quem conhece endereços internos do Firefox, usa o terminal ou mexe nos arquivos da conta consegue contorná-las.
- O instalador gráfico ainda não é lido pelo leitor de tela.
- A instalação ao lado de outro sistema ainda não é recomendada. Recomenda-se instalar o Tabula ocupando o disco inteiro, depois de copiar os arquivos importantes.
- No notebook Dell Latitude 5590, o computador não volta da suspensão: a tela fica preta e é preciso desligar no botão. Nesse modelo, prefira desligar em vez de suspender.
- O LibreOffice, ao salvar um arquivo .docx, tira o link de endereços que levam a uma parte da página (os que têm # no fim, como site.com.br/pagina#parte). O texto continua lá, mas sem o link.

## [0.2.0-alpha.1] - 2026-12-04

Primeira versão de testes. Serve para experimentar em computadores e laboratórios de teste, ainda não para uso diário nas escolas.

### Novidades

- Um só arquivo de instalação para escola e casa. O instalador pergunta onde o computador vai ser usado e quais faixas de idade vão usá-lo.
- Modo Infantil: tela cheia com ícones grandes e letra bastão, com GCompris (com vozes em português), Tux Paint e PROGRAMAR, que abre os labirintos de programação do GCompris. Para sair, um adulto digita a senha.
- Contas para crianças de 6 a 14 anos (área de trabalho simples, com atividades, desenho, digitação e editor de texto) e para adolescentes de 15 a 17 anos (escritório e programação em Python com o Thonny).
- Modo laboratório: na escola, as contas dos alunos voltam ao estado original a cada entrada. A pasta "Meus Trabalhos" é mantida.
- Filtro de sites para as contas das crianças e dos alunos, com o AdGuard DNS Família: bloqueia sites adultos e liga a busca segura no Google, no Bing e no YouTube.
- Veyon para o professor acompanhar os computadores da turma.
- Pendrive de laboratório: instala uma sala inteira sem perguntas, numerando os computadores.
- Visual do Tabula: tema claro com a barra Lousa e o botão Iniciar em Giz, ícones, papéis de parede, tela de entrada, menu de inicialização e tela de carregamento.
- Funciona sem internet e não coleta dados. As atualizações de segurança são instaladas sozinhas.

### Testado

- Em máquinas virtuais com 2 GB de memória: o sistema ao vivo inicia em BIOS, UEFI e UEFI com Secure Boot, e as sessões do adulto, do modo Infantil, do Fundamental e do Médio abrem.
- Instalação completa pelo pendrive de laboratório, seguida da primeira inicialização do computador instalado.
- Instalação pelo instalador gráfico (Calamares) apagando o disco, em máquina virtual, com as telas "Uso" e "Contas".

### Ainda não testado

- A instalação ao lado do Windows pelo instalador gráfico.
- O Veyon entre dois computadores reais.
- Computadores reais de escola, como os da Positivo.

### Problemas conhecidos

- Quando um site é bloqueado pelo filtro, aparece a página de bloqueio do AdGuard, que pode estar em inglês.
- Quando há outro sistema no computador, o menu de inicialização aparece, e algumas opções dele, como "UEFI Firmware Settings", ficam em inglês.
- Algumas tarefas de administração ainda precisam do Terminal. Veja os [guias](docs/README.md).
- O aplicativo de escritório padrão ainda não foi escolhido; por enquanto é o LibreOffice.

[0.3.0-alpha.2]: https://github.com/lucas-arantes/tabula-os/compare/v0.3.0-alpha.1...v0.3.0-alpha.2
[0.3.0-alpha.1]: https://github.com/lucas-arantes/tabula-os/compare/v0.2.0-alpha.1...v0.3.0-alpha.1
[0.2.0-alpha.1]: https://github.com/lucas-arantes/tabula-os/releases/tag/v0.2.0-alpha.1
