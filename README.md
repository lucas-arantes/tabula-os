# Tabula OS

O Tabula é um sistema operacional gratuito para computadores escolares e domésticos. É distribuído em português do Brasil, com aplicativos educativos pré-instalados, e funciona bem em computadores antigos, inclusive nos que não atendem aos requisitos oficiais do Windows 11.

> **Situação atual:** em desenvolvimento. A versão de testes mais recente é a 0.3.0-alpha.2. Os arquivos de instalação ficam na [seção de download do site](https://tabula-os.org/#baixar).
> Ela se destina a testes em computadores e laboratórios, e ainda não ao uso diário nas escolas.
> As mudanças de cada versão estão em [CHANGELOG.md](CHANGELOG.md), e as instruções de instalação, nos [guias](docs/README.md).

*English summary: [README.en.md](README.en.md).*

## Pensado para a escola

- Vírus feitos para Windows não funcionam no Tabula, e as atualizações de segurança são instaladas automaticamente, sem interromper a aula.
- O sistema e os aplicativos são gratuitos, inclusive para uso escolar, e quase todos são software livre (veja as [exceções](docs/acessibilidade.md#o-que-no-tabula-não-é-software-livre)).
- O Tabula funciona em computadores com 2 GB de memória.
- Os aplicativos educativos funcionam sem internet.
- No laboratório, a conta do aluno volta ao estado original a cada entrada, e os trabalhos ficam guardados em "Meus Trabalhos".
- As contas das crianças e dos alunos têm filtro de sites, e o professor acompanha a turma pelo Veyon.
- Pessoas cegas ou com baixa visão podem usar o computador desde a tela de entrada, com leitor de tela com voz em português, teclado virtual, alto contraste e texto ampliado.
- Menu, barra de tarefas e janelas seguem o modelo que professores e alunos já conhecem.
- O Tabula não coleta dados sobre o usuário nem sobre o uso do computador. Nas contas com filtro, as consultas de endereços de sites passam pelo AdGuard DNS Família, o serviço que faz o bloqueio.

## Na escola ou em casa

Um único arquivo de instalação atende aos dois casos. Durante a instalação, escolhe-se onde o computador será usado e quais faixas etárias vão usá-lo. Um mesmo computador pode ter contas para várias faixas etárias, cada uma com os aplicativos adequados.

| Conta | Para quem | O que tem |
|---|---|---|
| Infantil | Crianças de 2 a 5 anos | Tela cheia com ícones grandes e letra bastão, sem acesso às configurações: GCompris (com vozes em português), Tux Paint e labirintos de programação. |
| Fundamental | Crianças de 6 a 14 anos | Área de trabalho simples, com atividades, desenho, treino de digitação e editor de texto. |
| Médio | Adolescentes de 15 a 17 anos | Área de trabalho completa, com escritório e programação em Python. |
| Adulto | Professor ou responsável | Escritório, acompanhamento da turma com o Veyon e o pendrive de laboratório. |

Na escola, as contas dos alunos voltam ao estado original a cada entrada. Em casa, nada é apagado entre um uso e outro. Essas configurações ficam na [Central da Escola](docs/administrar.md), no menu da conta do adulto.

## Requisitos

- Computador de 64 bits (Intel ou AMD).
- 2 GB de memória para o perfil Infantil; 4 GB recomendados.
- 32 GB de espaço em disco.
- Pendrive de 8 GB para a instalação.

É possível experimentar o Tabula a partir do pendrive, sem instalá-lo no computador.

Recomenda-se instalar o Tabula ocupando o disco inteiro. O instalador também oferece a opção de instalar ao lado do Windows, mas ela ainda não é recomendada; antes de usá-la, faça uma cópia dos arquivos importantes. Para um laboratório inteiro, o [pendrive de laboratório](docs/laboratorio.md) instala todos os computadores sem configuração manual em cada um.

## Como o Tabula é feito

Informações técnicas:

- A base é o Debian 13 "Trixie" estável, com o ambiente de trabalho Xfce.
- Cada personalização é um pacote Debian (`tabula-base`, `tabula-infantil`, `tabula-laboratorio`, …), no modelo das *Debian Pure Blends*, o mesmo do Debian Edu. A partir da 0.3, os pacotes vêm de um repositório APT próprio e assinado, e o computador instalado recebe as correções da sua linha de versões.
- Sempre que possível, o projeto adota e configura programas existentes. Código novo é escrito apenas onde não há alternativa: o lançador infantil, a Central da Escola (painel de administração), o modo laboratório e o pendrive de laboratório, o filtro de sites, o tempo de tela e a acessibilidade de cada conta.
- A imagem ISO híbrida é gerada com live-build, e a instalação usa o Calamares. A cada mudança, a integração contínua gera a ISO e testa a inicialização em máquinas virtuais com 2 GB de memória, além de uma instalação completa pelo pendrive de laboratório.
- As versões seguem o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/).

## Princípios

1. Mínimo: escolher, configurar e documentar o que já existe.
2. Um aplicativo para cada tarefa.
3. Familiaridade: quem já usou um computador consegue usar o Tabula desde o primeiro dia.
4. Leveza com acabamento cuidadoso: o desempenho vem do que fica de fora, e não de uma aparência antiquada.
5. Funcionamento sem internet.
6. Previsibilidade: mudanças que alteram o uso do sistema são lançadas nas férias de janeiro.
7. Privacidade: nenhuma coleta de dados.
8. Acessibilidade desde o início.
9. Instalação acessível a quem não tem conhecimento técnico, que muitas vezes é um professor.

## Como contribuir

É possível contribuir com testes em computadores reais, relatos de uso em sala de aula, revisão de textos, design e programação. Consulte o [guia de contribuição](CONTRIBUTING.md).

## Sobre o nome

*Tabula* é a palavra latina para a tábua de escrever, a lousa. *Tábula rasa* é a lousa apagada, pronta para recomeçar, como o laboratório que volta ao estado original a cada aula.

## Licença

- Código: [GNU GPL versão 3 ou posterior](LICENSE) (GPL-3.0-or-later).
- Documentação, planos de aula e arte: [Creative Commons Attribution-ShareAlike 4.0](LICENSES/CC-BY-SA-4.0.txt) (CC BY-SA 4.0).

Os programas de terceiros incluídos no Tabula mantêm suas próprias licenças.

O Tabula é um projeto independente, sem vínculo com o Projeto Debian nem com a Microsoft. Debian é uma marca registrada de Software in the Public Interest, Inc. Windows é uma marca registrada de Microsoft Corporation.
