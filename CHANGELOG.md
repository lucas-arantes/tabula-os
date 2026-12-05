# Mudanças

O Tabula segue o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/), e este arquivo segue o formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [Não publicado]

### Novidades

- A Central da Escola reúne numa janela as tarefas do adulto: modo escola ou casa, criar contas, guardar o modelo do laboratório, ligar e desligar o filtro de sites, acompanhar as atualizações e salvar um relatório para quem ajuda com os computadores. Ela fica no menu da conta do adulto e pede a senha só para mudanças.
- Guia "Primeira aula com o Tabula" para professores, com três planos de aula para a Educação Infantil e o 1º ano: contar com o GCompris, desenhar no Tux Paint e programar o caminho do Tux. Cada plano indica os objetivos da BNCC e da BNCC Computação que trabalha.

### Mudanças

- O visual ficou mais neutro, com uma só cor de destaque: o azul-ardósia do Tabula. Seleções, pastas, controles deslizantes, o botão Iniciar, o menu de inicialização e o instalador deixaram o laranja, que agora aparece só no logotipo e nos papéis de parede.
- O sistema usa um só programa de bloqueio de tela, o do Xfce. Antes, dois programas podiam bloquear a tela, cada um com uma tela diferente.
- As contas sem senha, das crianças e dos alunos, não bloqueiam mais a tela quando o computador fica parado.
- O pendrive do Tabula se identifica como Tabula, e não mais como Debian.
- Os computadores com Tabula recebem pela internet as correções dos pacotes do próprio Tabula, e não só as do Debian. Cada versão tem sua linha de correções: um computador na 0.3 só passa para a 0.4 quando alguém decide atualizar.
- O filtro de sites desligado continua desligado depois de reiniciar o computador.
- O GCompris abre direto nas atividades, sem a janela de boas-vindas e sem perguntar se deve baixar vozes. Antes, essas perguntas, que uma criança pequena não sabe responder, voltavam a cada aula nos computadores de laboratório.
- Se o repositório do Tabula sair do ar, os computadores continuam recebendo as atualizações de segurança do Debian. Antes, uma correção do Tabula pendente podia travar todas as atualizações automáticas.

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

[0.2.0-alpha.1]: https://github.com/lucas-arantes/tabula-os/releases/tag/v0.2.0-alpha.1
