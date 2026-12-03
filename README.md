# Tabula

*Toda aula começa do zero.*

O Tabula é um sistema gratuito para computadores de escolas e famílias brasileiras. Vem todo em português, com aplicativos educativos já instalados, e roda bem nos computadores que a escola já tem, inclusive os que não aceitam o Windows 11.

> **Situação atual:** em desenvolvimento. Ainda não há versão para baixar.
> A primeira versão de testes é dedicada à Educação Infantil, em um computador por vez.

*English summary: [README.en.md](README.en.md).*

## Pensado para a escola

- Os vírus feitos para Windows não funcionam no Tabula, e as atualizações de segurança são instaladas sozinhas, sem atrapalhar a aula.
- Não há nada para pagar nem piratear. O sistema e os aplicativos são livres e gratuitos, inclusive para uso na escola.
- Computadores antigos voltam a ficar rápidos: o Tabula funciona a partir de 2 GB de memória.
- Os aplicativos educativos funcionam sem internet.
- *(Planejado)* O laboratório se arruma sozinho. Quando o aluno sai, o computador volta ao estado original, e os trabalhos ficam guardados em "Meus Trabalhos".
- Menu, barra de tarefas e janelas funcionam do jeito que professores e alunos já conhecem.
- O Tabula não coleta dados sobre você nem sobre o uso do computador.

## Perfis

Cada computador é preparado para quem vai usá-lo.

| Perfil | Para quem | Situação |
|---|---|---|
| Infantil | Crianças da Educação Infantil. Tela cheia com ícones grandes e letra bastão, sem acesso às configurações. | Em desenvolvimento |
| Fundamental | Alunos do Ensino Fundamental. | Planejado |
| Médio | Alunos do Ensino Médio. | Planejado |
| Professor | Gestão da sala de aula, painel da escola e aplicativos de escritório. | Planejado |
| Família | Uso em casa, com controle dos pais. | Planejado |

O perfil Infantil começa com o GCompris, que traz atividades educativas para crianças de 2 a 10 anos, e o Tux Paint, para desenhar.

## O que você vai precisar

- Computador de 64 bits (Intel ou AMD).
- 2 GB de memória no perfil Infantil; 4 GB recomendados.
- 32 GB de espaço em disco.
- Um pendrive de 8 GB para a instalação.

Dá para experimentar o Tabula direto do pendrive, sem mexer no computador. Na hora de instalar, você vai escolher entre a **Instalação rápida**, que apaga o disco e deixa só o Tabula, e a opção **Ao lado do Windows**, em que você escolhe qual sistema usar ao ligar o computador.

## Como o Tabula é feito

Para quem tem interesse técnico:

- A base é o Debian 13 "Trixie" estável, com o ambiente de trabalho Xfce.
- Cada personalização é um pacote Debian (`tabula-base`, `tabula-infantil`, …) distribuído por um repositório APT próprio. É o modelo das *Debian Pure Blends*, o mesmo do Debian Edu.
- Sempre que possível, escolhemos e configuramos programas que já existem. Só escrevemos código novo onde não há alternativa: o lançador infantil, o assistente de primeiro uso, a Central da Escola (painel de administração) e o modo laboratório.
- A imagem ISO híbrida é gerada com live-build, e a instalação usa o Calamares.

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
