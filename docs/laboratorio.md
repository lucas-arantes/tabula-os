# Pendrive de laboratório

Com um pendrive de laboratório, você instala o Tabula em todos os computadores de uma sala sem responder perguntas em cada um. Os computadores recebem os nomes `tabula-lab-01`, `tabula-lab-02` e assim por diante (em casa, `tabula-casa-01`, `tabula-casa-02`), já com as contas, o modo laboratório, o filtro de sites e, no modo escola, o Veyon prontos.

**Atenção:** a instalação de laboratório apaga todo o disco de cada computador.

## 1. Preparar o pendrive

Faça isso uma vez, no computador do professor, que já precisa ter o Tabula instalado. Você vai precisar do arquivo `.iso` do Tabula e de um pendrive de 8 GB ou mais.

Conecte o pendrive, abra o Terminal e descubra o nome dele:

```bash
lsblk -o NAME,SIZE,MODEL,TRAN
```

O pendrive é o que tem `usb` na última coluna, por exemplo `sdb`. Depois rode, trocando `tabula.iso` pelo nome do arquivo baixado e `/dev/sdb` pelo pendrive:

```bash
sudo tabula-preparar-pendrive tabula.iso /dev/sdb
```

O programa pergunta se o uso é na escola ou em casa, quais faixas de idade vão ter conta (por exemplo `infantil,fundamental`) e o nome e a senha da conta de adulto que cada computador vai ter.

Para não apagar o disco errado, ele só aceita discos ligados pela USB e pede que você digite `APAGAR` antes de gravar. Confira o nome do disco: um HD externo também é ligado pela USB e seria aceito. No modo escola, o pendrive também leva a chave do Veyon deste computador, para que o professor possa acompanhar a turma. No modo casa, o pendrive vai sem a chave e o Veyon fica desligado.

Antes de preparar o pendrive, saiba que:

- Todos os computadores recebem a mesma senha de adulto. O pendrive guarda essa senha cifrada, numa parte que qualquer computador consegue ler, e uma senha fraca pode ser descoberta por quem pegar o pendrive. Use uma senha forte, guarde o pendrive em lugar seguro e apague-o quando terminar o laboratório.
- Cada pendrive numera os computadores a partir de 01 (`tabula-lab-01`, `tabula-lab-02`…). Para usar dois pendrives, ou para dois laboratórios na mesma escola, dê a cada pendrive um começo de nome diferente com a opção `--prefixo`, por exemplo `--prefixo tabula-sala2`. Senão, dois computadores podem ficar com o mesmo nome, e o Veyon se confunde.

## 2. Instalar cada computador

1. Conecte o pendrive e ligue o computador pelo pendrive (veja o passo 2 de [Instalar em um computador](instalar.md)).
2. No menu do Tabula, escolha **"Instalar no laboratório (apaga o disco)"**.
3. A tela mostra qual disco será apagado e conta 15 segundos. Para cancelar, aperte qualquer tecla: o Tabula abre normalmente, sem instalar nada.
4. A instalação leva poucos minutos. No fim, o computador reinicia. Tire o pendrive e leve para o próximo.

O instalador não continua se o computador tiver mais de um disco interno, para não arriscar apagar o disco errado.

## 3. Depois

O pendrive guarda a lista dos computadores instalados no arquivo `instalados.txt`. Para acompanhá-los pelo Veyon, conecte o pendrive no computador do professor e veja [Acompanhar a turma com o Veyon](veyon.md).

O pendrive de laboratório instala sem tela e sem voz. Depois da instalação, ligue o leitor de tela ou o teclado virtual na tela de entrada de cada computador, ou na Central da Escola para uma conta. Para guardar as preferências do Orca de uma conta, ajuste e salve o modelo dela. Veja o [guia de acessibilidade](acessibilidade.md).

## Se algo der errado

A tela explica o problema e espera você apertar uma tecla. Cada tentativa deixa um registro na pasta `registros` do pendrive, que pode ser aberta em qualquer computador. Mande esse arquivo junto quando [relatar um problema](../CONTRIBUTING.md#relatar-um-problema).
