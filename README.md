# Tabula

*Gratuito, em português e pronto para a aula.*

O Tabula é um sistema gratuito para computadores de escolas e famílias brasileiras. Vem todo em português, com aplicativos educativos já instalados, e roda bem nos computadores que a escola já tem, inclusive os que não aceitam o Windows 11.

> **Situação atual:** em desenvolvimento. A versão de testes 0.2.0-alpha.1 está marcada no código, mas ainda não há arquivo para baixar.
> Ela serve para experimentar em computadores e laboratórios de teste, ainda não para o dia a dia da escola.
> Veja o que mudou em [CHANGELOG.md](CHANGELOG.md) e como instalar nos [guias](docs/README.md).

*English summary: [README.en.md](README.en.md).*

## Pensado para a escola

- Os vírus feitos para Windows não funcionam no Tabula, e as atualizações de segurança são instaladas sozinhas, sem atrapalhar a aula.
- Não há nada para pagar nem piratear. O sistema e os aplicativos são gratuitos, inclusive para uso na escola, e quase tudo é software livre (veja as [exceções](docs/acessibilidade.md#o-que-no-tabula-não-é-software-livre)).
- Computadores antigos voltam a ficar rápidos: o Tabula funciona a partir de 2 GB de memória.
- Os aplicativos educativos funcionam sem internet.
- O laboratório se arruma sozinho. A cada entrada, a conta do aluno volta ao estado original, e os trabalhos ficam guardados em "Meus Trabalhos".
- As contas das crianças e dos alunos têm filtro de sites, e o professor acompanha a turma pelo Veyon.
- Quem não enxerga ou enxerga pouco usa o computador desde a tela de entrada: leitor de tela com voz em português, teclado virtual, alto contraste e texto maior.
- Menu, barra de tarefas e janelas funcionam do jeito que professores e alunos já conhecem.
- O Tabula não coleta dados sobre você nem sobre o uso do computador. Nas contas com filtro, os endereços dos sites passam pelo AdGuard DNS Família, o serviço que faz o bloqueio.

## Na escola ou em casa

Um só arquivo de instalação serve para os dois casos. Na instalação, você escolhe onde o computador vai ser usado e quais faixas de idade vão usá-lo. Um mesmo computador pode ter contas para várias idades, cada uma com os aplicativos certos.

| Conta | Para quem | O que tem |
|---|---|---|
| Infantil | Crianças de 2 a 5 anos | Tela cheia com ícones grandes e letra bastão, sem acesso às configurações: GCompris (com vozes em português), Tux Paint e labirintos de programação. |
| Fundamental | Crianças de 6 a 14 anos | Área de trabalho simples, com atividades, desenho, treino de digitação e editor de texto. |
| Médio | Adolescentes de 15 a 17 anos | Área de trabalho completa, com escritório e programação em Python. |
| Adulto | Professor ou responsável | Escritório, acompanhamento da turma com o Veyon e o pendrive de laboratório. |

Na escola, as contas dos alunos voltam ao estado original a cada entrada. Em casa, nada é apagado entre um uso e outro. Essas configurações ficam na [Central da Escola](docs/administrar.md), no menu da conta do adulto.

## O que você vai precisar

- Computador de 64 bits (Intel ou AMD).
- 2 GB de memória no perfil Infantil; 4 GB recomendados.
- 32 GB de espaço em disco.
- Um pendrive de 8 GB para a instalação.

Dá para experimentar o Tabula direto do pendrive, sem mexer no computador. Na hora de instalar, apague o disco e deixe só o Tabula. O instalador também oferece instalar ao lado do Windows, mas essa opção falhou no notebook de testes da 0.3, então copie antes os arquivos que quiser guardar. Para um laboratório inteiro, o [pendrive de laboratório](docs/laboratorio.md) instala todos os computadores sem perguntas.

## Como o Tabula é feito

Para quem tem interesse técnico:

- A base é o Debian 13 "Trixie" estável, com o ambiente de trabalho Xfce.
- Cada personalização é um pacote Debian (`tabula-base`, `tabula-infantil`, `tabula-laboratorio`, …). É o modelo das *Debian Pure Blends*, o mesmo do Debian Edu. A partir da 0.3, os pacotes vêm de um repositório APT próprio e assinado, e o computador instalado recebe as correções da linha dele.
- Sempre que possível, escolhemos e configuramos programas que já existem. Só escrevemos código novo onde não há alternativa: o lançador infantil, a Central da Escola (painel de administração), o modo laboratório e o pendrive de laboratório, o filtro de sites, o tempo de tela e a acessibilidade de cada conta.
- A imagem ISO híbrida é gerada com live-build, e a instalação usa o Calamares. A cada mudança, a integração contínua gera a ISO e testa a inicialização em máquinas virtuais com 2 GB de memória, além de uma instalação completa pelo pendrive de laboratório.
- As versões seguem o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/).

## Princípios

1. Construir o mínimo: escolher, configurar e documentar o que já existe.
2. Um aplicativo para cada tarefa.
3. Familiar: quem já usou um computador se vira no primeiro dia.
4. Leve, mas caprichado. A velocidade vem do que deixamos de fora, e não de uma aparência antiquada.
5. Funciona sem internet.
6. Previsível: nada de mudanças grandes durante o ano letivo. Novidades maiores chegam nas férias de janeiro.
7. Privado: nenhuma coleta de dados.
8. Acessível desde o começo.
9. Feito para quem instala sem ser técnico, que muitas vezes é um professor.

## Como ajudar

Testar em computadores reais, contar sua experiência como professor, revisar textos, desenhar e programar são formas de ajudar. O [guia de contribuição](CONTRIBUTING.md) explica como.

## Sobre o nome

*Tabula* é a palavra latina para a tábua de escrever, a lousa. *Tábula rasa* é a lousa apagada, pronta para começar de novo, como o laboratório que volta ao estado original a cada aula.

## Licença

- Código: [GNU GPL versão 3 ou posterior](LICENSE) (GPL-3.0-or-later).
- Documentação, planos de aula e arte: [Creative Commons Atribuição-CompartilhaIgual 4.0](LICENSES/CC-BY-SA-4.0.txt) (CC BY-SA 4.0).

Os programas de terceiros incluídos no Tabula mantêm suas próprias licenças.

O Tabula é um projeto independente, sem vínculo com o Projeto Debian nem com a Microsoft. Debian é marca registrada da Software in the Public Interest, Inc. Windows é marca registrada da Microsoft Corporation.
