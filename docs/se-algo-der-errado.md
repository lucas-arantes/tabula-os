# Se algo der errado

Os problemas mais comuns e o que fazer em cada um. Quando nada aqui resolver, veja [Pedir ajuda](#pedir-ajuda), no fim da página.

## O computador está sem internet

Clique no ícone de rede, no canto de baixo da tela, perto do relógio. Ele mostra as redes Wi-Fi que o computador encontra: escolha a sua e digite a senha dela. Num computador ligado por cabo, confira se o cabo está bem encaixado nas duas pontas.

- Teste a internet em outro aparelho, no mesmo lugar. Se também não funcionar, o problema está no roteador ou na operadora.
- Algumas placas de Wi-Fi antigas da Broadcom precisam de um programa que não vem no Tabula. Veja como saber se é o caso e como instalar em [Depois de instalar](instalar.md#depois-de-instalar).

Mesmo sem internet, o computador continua funcionando: os aplicativos, a pasta "Meus Trabalhos" e as leituras da página Extras, como a Wikipédia e o Wikcionário (se você instalou), não precisam dela.

## Um site não abre numa conta de criança ou aluno

As contas das crianças e dos alunos passam por um filtro de sites. A página de erro mostra quem bloqueou:

- "Servidor não encontrado": o site está na lista de bloqueados deste computador, ou não existe. Confira o endereço.
- Uma página de aviso do AdGuard ou um alerta de segurança: o filtro do AdGuard bloqueou o site.

Se o site é para estudar e foi bloqueado por engano, entre na conta do adulto, abra a Central da Escola e libere o site em **Filtro de sites**. O navegador pode levar cerca de um minuto para perceber a mudança. Veja [Filtro de sites](administrar.md#filtro-de-sites).

Se o site também não abre na conta do adulto, o filtro não é a causa: o site pode estar fora do ar.

## Esqueci a senha do adulto

Sem a senha do adulto não dá para abrir a Central nem instalar nada. Dá para trocar a senha usando o pendrive do Tabula, sem apagar nada do computador.

1. Ligue o computador pelo pendrive do Tabula e escolha experimentar, sem instalar (veja [Instalar o Tabula](instalar.md)).
2. Abra o Terminal no menu **Iniciar** e rode:

   ```bash
   lsblk -o NAME,FSTYPE,LABEL,SIZE
   ```

   Procure a linha `ext4` maior, no disco do computador (não no pendrive). O nome dela fica na primeira coluna, por exemplo `sda2` ou `nvme0n1p2`.
3. Rode os comandos abaixo, trocando `sda2` pelo nome que você achou. O pendrive não pede senha para o `sudo`.

   ```bash
   sudo mount /dev/sda2 /mnt
   grep sudo /mnt/etc/group
   ```

   O nome da conta do adulto aparece depois dos dois-pontos, no fim da linha (por exemplo, `sudo:x:27:professor`).
4. Troque a senha dessa conta. O Terminal pede a senha nova duas vezes e não mostra nada enquanto você digita.

   ```bash
   sudo chroot /mnt passwd professor
   sudo umount /mnt
   ```

5. Desligue, tire o pendrive e ligue o computador. Entre com a senha nova.

Qualquer pessoa com um pendrive e acesso ao computador consegue fazer isso. Se isso preocupa, ponha uma senha na configuração da placa-mãe (BIOS/UEFI) e impeça que o computador ligue por pendrive.

## A tela ficou preta ou o computador travou

Primeiro mexa o mouse ou aperte uma tecla: a tela apaga sozinha depois de alguns minutos sem uso. Se ela não voltar e nada responder, segure o botão de ligar por uns 5 segundos até o computador desligar, e ligue de novo. O que não foi salvo se perde, mas a pasta "Meus Trabalhos" e o resto do computador ficam como estavam.

Se isso acontece sempre depois de fechar a tampa do notebook ou de escolher **Suspender**, este computador pode não voltar da suspensão com o Tabula. Até haver uma correção, prefira desligar em vez de suspender, e [relate o problema](#pedir-ajuda) dizendo o modelo do computador.

## Uma atualização foi interrompida

Se o computador desligou no meio de uma atualização (por falta de luz, por exemplo), o Tabula termina o serviço sozinho na próxima atualização automática. Para não esperar, entre na conta do adulto, abra a Central da Escola e clique em **Procurar atualizações agora**, em **Atualizações**.

Se a Central não abrir, rode no Terminal da conta do adulto:

```bash
sudo dpkg --configure -a
sudo apt -f install
```

## Pedir ajuda

Na conta do adulto, abra a Central da Escola e vá em **Relatar um problema**. A Central monta um arquivo com a versão do Tabula, as peças do computador, os serviços com erro e se o computador foi desligado normalmente nas últimas vezes em que foi usado, sem documentos, sites visitados nem senhas. Salve o arquivo num pendrive e entregue a quem cuida dos computadores, contando o que aconteceu e o que você já tentou. Para avisar o projeto Tabula, mande o arquivo para **contato@pospor.com**, ou abra uma issue como explica [Relatar um problema](../CONTRIBUTING.md#relatar-um-problema).
