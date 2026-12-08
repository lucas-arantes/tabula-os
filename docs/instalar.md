# Instalar o Tabula em um computador

## O que você precisa

- O arquivo do Tabula (um `.iso` de cerca de 2,7 GB). Ele fica na [seção de download do site](https://tabula-os.org/#baixar).
- Um pendrive de 8 GB ou mais. Tudo o que está nele será apagado.
- Um computador de 64 bits com pelo menos 2 GB de memória e 32 GB de disco.

## 1. Gravar o pendrive

No Windows, use o [Rufus](https://rufus.ie/pt_BR/) ou o [balenaEtcher](https://etcher.balena.io/): escolha o arquivo do Tabula, escolha o pendrive e clique em gravar. No Linux, use o aplicativo "Discos" e a opção "Restaurar imagem de disco".

## 2. Ligar o computador pelo pendrive

Com o pendrive conectado, ligue o computador e abra o menu de inicialização. A tecla muda de fabricante para fabricante: costuma ser F12, F11, F10, F9, Esc ou F8, apertada logo que o computador liga. Escolha o pendrive.

Aparece o menu do Tabula. Em 5 segundos ele abre sozinho em "Experimentar o Tabula". Se a tela ficar preta ou piscando, desligue, ligue de novo e escolha "Experimentar o Tabula (se a tela falhar)".

Para experimentar com leitor de tela, alto contraste e texto maior, escolha "Experimentar o Tabula com acessibilidade" (tecla A). Se o leitor de tela estiver ligado durante a instalação, o computador instalado começa com ele ligado. O instalador ainda não é lido pelo leitor de tela. Veja o [guia de acessibilidade](acessibilidade.md).

## 3. Experimentar

O Tabula abre sem mexer no computador. Na área de trabalho há dois ícones:

- "Modo Infantil" mostra o que as crianças vão ver. Para voltar, use o botão SAIR no canto da tela.
- "Instalar o Tabula" começa a instalação.

Em alguns computadores com placa de Wi-Fi antiga da Broadcom, o Wi-Fi não aparece ao experimentar. Dá para resolver depois de instalar: veja [Depois de instalar](#depois-de-instalar).

## 4. Instalar

O instalador faz algumas perguntas:

1. Idioma, local e teclado já vêm em português do Brasil, com o fuso de São Paulo e o teclado ABNT2. Escolha sua cidade se o fuso for outro.
2. Em "Uso", escolha "Na escola" ou "Em casa". Na escola, as contas dos alunos voltam ao estado original a cada entrada. Em casa, nada é apagado entre um uso e outro, e o Veyon, que na escola deixa o professor ver as telas dos alunos, fica desligado. Depois dá para pôr um limite de tempo por dia nas contas das crianças pela Central da Escola.
3. Em "Contas", marque as faixas de idade que vão usar o computador: crianças de 2 a 5 anos, de 6 a 14 anos ou adolescentes de 15 a 17 anos. Um clique marca a faixa e outro clique desmarca. É preciso marcar pelo menos uma. Cada faixa vira uma conta sem senha, com os aplicativos certos para a idade. Se só uma faixa for marcada, a conta dela entra sozinha quando o computador ligar. Se forem mais, cada pessoa escolhe a sua na tela de entrada.
4. No disco, há duas opções principais. Apagar o disco deixa só o Tabula no computador e apaga todo o resto, Windows e arquivos. Instalar ao lado mantém o Windows, e ao ligar você escolhe qual usar. **Atenção:** a instalação ao lado do Windows ainda não é recomendada. Use a opção de apagar o disco e, antes, copie para outro lugar os arquivos que quiser guardar.
5. Por fim, crie a conta do adulto que cuida do computador (na escola, o professor). Guarde bem a senha: ela é pedida para sair do modo Infantil e para mudar configurações.

A instalação leva alguns minutos. No fim, tire o pendrive e reinicie.

## Depois de instalar

- Se o computador tem só uma conta de criança ou aluno, ela entra sozinha ao ligar. Se tem mais de uma, a tela de entrada mostra todas para cada pessoa escolher a sua.
- O trabalho das crianças fica na pasta "Meus Trabalhos", que nunca é apagada.
- As contas das crianças e dos alunos passam por um filtro de sites: sites adultos ficam bloqueados e a busca segura fica sempre ligada em buscadores como Google, Bing e Yandex, no YouTube e em outros sites que têm busca segura. A conta do adulto não tem filtro. No modo casa, a Central da Escola permite tirar o filtro de uma conta.
- As atualizações de segurança são instaladas sozinhas quando há internet.
- Algumas placas de Wi-Fi antigas da Broadcom precisam de um firmware que não vem no Tabula. Nesses computadores, o Wi-Fi não funciona ao experimentar pelo pendrive nem logo depois de instalar. Para saber se é o seu caso, entre na conta do adulto, abra o Terminal e rode `lspci | grep -i 'network controller'`. Se não aparecer nenhuma linha com a palavra Broadcom, estes passos não servem para o seu computador. Se aparecer, ligue o computador à internet com um cabo de rede e rode no Terminal:

  ```bash
  sudo apt update
  sudo apt install firmware-b43-installer
  ```

  Digite a senha do adulto quando ela for pedida e aperte Enter. A senha não aparece na tela enquanto você digita. Se o Terminal perguntar se você quer continuar, aperte Enter de novo. No fim, reinicie o computador. Se o Wi-Fi continuar sem aparecer, rode `sudo apt install firmware-b43legacy-installer`, que serve para placas ainda mais antigas, e reinicie de novo. Se nem assim funcionar, estes passos não resolvem o problema desse computador.
