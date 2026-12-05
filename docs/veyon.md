# Acompanhar a turma com o Veyon

O Veyon deixa o professor ver as telas dos alunos, mostrar a própria tela para a turma e travar os computadores para chamar a atenção. Ele só funciona com os computadores na mesma rede.

## Computador do professor

Se você preparou um [pendrive de laboratório](laboratorio.md), este computador já é o do professor. Se não, rode uma vez no Terminal:

```bash
sudo tabula-veyon professor
```

Isso cria a chave do professor e salva a parte pública em `/var/lib/tabula/veyon/tabula.pem`.

## Computadores dos alunos

Os computadores instalados com o pendrive de laboratório já confiam na chave do professor. Em um computador instalado de outro jeito, copie o arquivo `tabula.pem` para ele (por exemplo, num pendrive) e rode:

```bash
sudo tabula-veyon aluno tabula.pem
```

Nos computadores que não são de aluno, o Veyon fica desligado e não gasta memória.

## Montar a lista da turma

No computador do professor, adicione os computadores dos alunos pelo nome. Com o pendrive de laboratório conectado, a lista já está pronta no arquivo `instalados.txt`:

```bash
sudo tabula-veyon turma adicionar $(cut -d' ' -f1 /media/$USER/TABULALAB/instalados.txt)
```

Também dá para digitar os nomes:

```bash
sudo tabula-veyon turma adicionar tabula-lab-01 tabula-lab-02 tabula-lab-03
```

Depois, abra o **Veyon Master** pelo menu Iniciar. Os computadores aparecem na sala "Laboratório".

Para conferir a função de um computador: `sudo tabula-veyon estado`. Para desligar o Veyon em um computador: `sudo tabula-veyon desligar`.

## No modo casa

No modo casa, o Veyon fica desligado: o computador da família não aceita a chave de nenhum professor, e ninguém vê a tela dele pelo Veyon. Quando um computador de aluno passa para o modo casa, o Tabula desliga o Veyon e apaga a chave do professor. Se ele voltar para o modo escola, rode de novo `sudo tabula-veyon aluno tabula.pem`. O computador do professor guarda a chave: de volta ao modo escola, rode `sudo tabula-veyon professor`.

O Veyon Master e o Veyon Configurator também saem do menu de todas as contas, e a Central da Escola não mostra a página Sala de aula. O menu muda na próxima vez que cada pessoa entrar na conta.
