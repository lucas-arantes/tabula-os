# Central da Escola

A Central da Escola reúne as configurações do computador em uma janela só. Ela fica no menu, em **Configurações > Central da Escola**, e aparece só na conta do adulto. As contas das crianças e dos alunos não a mostram.

Olhar as configurações não pede senha. Para mudar alguma coisa, a Central pede a senha do adulto e a guarda por alguns minutos, para você fazer várias mudanças seguidas.

## Contas e modo

O **modo escola** é para computadores que muitos alunos usam: as contas dos alunos voltam ao estado original a cada entrada. O **modo casa** é para o computador da família. Ao trocar o modo, as contas mudam de nome junto (por exemplo, "Alunos do Fundamental" vira "Crianças").

Cada faixa de idade tem uma conta sem senha. Para criar a conta que falta, clique em **Criar conta** ao lado dela. As contas podem ser acrescentadas, mas a Central não apaga nenhuma.

## Laboratório

No modo escola, as contas dos alunos voltam ao modelo a cada entrada. Só a pasta "Meus Trabalhos" é mantida.

Para mudar o modelo de uma conta (por exemplo, para deixar atalhos na área de trabalho):

1. Entre na conta do aluno e arrume do jeito que quiser.
2. Saia da conta.
3. Entre na sua conta, abra a Central, vá em **Laboratório** e clique em **Guardar a arrumação atual como modelo** ao lado da conta.

## Filtro de sites

As contas das crianças e dos alunos usam o AdGuard DNS Família, que bloqueia sites adultos e liga a busca segura no Google, no Bing e no YouTube. A conta do adulto não tem filtro.

O interruptor em **Filtro de sites** liga e desliga o filtro de todas essas contas. O filtro continua desligado depois de reiniciar o computador, até alguém ligar de novo.

Um site bloqueado aparece como erro de conexão, sem uma página explicando o bloqueio. Escolher sites para liberar ou bloquear vai chegar numa próxima versão.

## Atualizações

O computador instala sozinho, todo dia, as atualizações de segurança e as correções do Tabula. A página **Atualizações** mostra:

- a versão do Tabula e a linha de correções que o computador segue (por exemplo, 0.3);
- até quando essa linha recebe correções, quando a próxima versão já tiver saído;
- a data da última atualização automática;
- um aviso quando alguma atualização precisa reiniciar o computador.

O botão **Procurar atualizações agora** faz a busca na hora, em segundo plano. Uma versão nova do Tabula (por exemplo, da 0.3 para a 0.4) nunca entra sozinha: ela vai ser oferecida nesta página, nas férias de janeiro.

## Sala de aula (Veyon)

Mostra se este é o computador do professor, um computador de aluno ou se o Veyon está desligado. O pendrive de laboratório configura isso na instalação. Para mudar à mão, veja o guia [Acompanhar a turma com o Veyon](veyon.md).

## Relatar um problema

Esta página monta um arquivo de texto curto sobre o computador: a versão e as configurações do Tabula, as peças do computador e os serviços com erro. O arquivo não leva documentos, sites visitados nem senhas. O texto aparece inteiro na tela antes de você salvar.

Escolha onde salvar (um pendrive ou a área de trabalho), clique em **Salvar relatório** e entregue o arquivo a quem cuida dos computadores, contando o que aconteceu.

## Pelo terminal

As mesmas tarefas funcionam no terminal, com a senha do adulto. Elas servem quando a Central não abre ou para quem prefere comandos.

```bash
sudo tabula-configurar --listar                # contas existentes
sudo tabula-configurar --contas medio          # criar a conta dos adolescentes
sudo tabula-configurar --modo casa             # mudar o modo (escola ou casa)
sudo tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental
sudo tabula-filtro-aplicar --estado            # quais contas têm filtro
tabula-central --relatorio > relatorio.txt     # o relatório, sem abrir a janela
```

Os nomes das contas são `criancas`, `alunos-fundamental` e `alunos-medio`.

## Aplicativos do modo Infantil

A lista de aplicativos do modo Infantil fica em `/usr/share/tabula/infantil/aplicativos.conf`. Para mudá-la neste computador, copie o arquivo para `/etc/tabula/infantil/aplicativos.conf` e edite a cópia. As instruções estão no próprio arquivo.
