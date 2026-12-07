# Como contribuir com o Tabula

O Tabula tem um único mantenedor. Testes, retorno de professores, textos e design ajudam tanto quanto código.

## Formas de ajudar

- Testar em computadores reais, principalmente PCs antigos de escola (Positivo e parecidos), e contar o que funcionou e o que não funcionou.
- Contar, como professor, coordenador ou gestor, o que falta, o que confunde e o que atrapalha a aula.
- Melhorar mensagens do sistema, documentação e guias para professores.
- Cuidar de ícones, telas, cores e acessibilidade.
- Programar em Python e GTK, empacotar para o Debian, mexer no live-build, no Calamares ou na integração contínua.

## Antes de começar

Pull requests são bem-vindos. Se a mudança for grande (um aplicativo novo, a troca de um componente, uma mudança no comportamento padrão), abra uma issue antes para conversarmos, assim ninguém perde trabalho. Procure também nas issues existentes antes de abrir uma nova.

## Relatar um problema

Abra uma issue contando:

- a versão do Tabula;
- o modelo do computador, a quantidade de memória e se o disco é HD ou SSD;
- o que você fez, o que esperava que acontecesse e o que aconteceu;
- se possível, uma foto ou captura da tela.

Não precisa saber termos técnicos: descreva do seu jeito.

Quem não tem conta no GitHub pode mandar as mesmas informações para **contato@pospor.com**. O relatório que a Central da Escola salva em **Relatar um problema** já traz a versão e as peças do computador: mande o arquivo junto.

Falhas de segurança não vão em issue pública. Veja [SECURITY.md](SECURITY.md).

## O que guia as decisões

Primeiro procuramos um programa que já existe para escolher, configurar e documentar. Só escrevemos código novo quando não há alternativa.

Cada tarefa tem um aplicativo. Ao propor um aplicativo novo, explique qual tarefa ele cobre e por que os aplicativos atuais não dão conta.

O sistema precisa rodar bem com 2 GB de memória e disco HD, sem parecer antiquado, e precisa funcionar sem internet.

Mudanças que alteram o jeito de usar entram nas férias de janeiro, nunca durante o ano letivo.

O Tabula não tem telemetria. Toda conexão de rede feita pelo sistema precisa de uma justificativa.

Leitor de tela, teclado virtual, alto contraste e navegação por teclado precisam continuar funcionando depois de cada mudança.

O sistema é feito para quem não é técnico. Se uma tarefa exige o terminal, ela ainda não está pronta.

Os aplicativos vêm dos repositórios do Debian. Usamos Flatpak só quando o aplicativo não existe no Debian ou está desatualizado, e não usamos Snap.

## Textos para quem usa o Tabula

- Escreva em português do Brasil, falando com a pessoa por "você".
- Evite jargão: "aplicativos", nunca "pacotes"; "atualizações", nunca "upgrades".
- Uma mensagem de erro diz o que fazer em seguida.
- No perfil Infantil, os rótulos são em CAIXA ALTA (letra bastão).

## Código

As instruções para compilar e testar, e o padrão de código, serão publicadas junto com o código da primeira versão. Até lá:

- Prefira mudanças pequenas, uma por pull request.
- Na mensagem do commit, explique por que a mudança foi feita, não só o que mudou.
- Mensagens de commit e comentários podem ser em português ou inglês.

O Tabula segue o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/). A versão fica no arquivo `VERSION`, e todos os pacotes do Tabula usam a mesma. Para mudá-la, edite o arquivo e rode `tools/versao.py --aplicar`.

## Licença das contribuições

Ao contribuir, você concorda que o código seja distribuído sob a [GPL-3.0-or-later](LICENSE) e que documentação, planos de aula e arte sejam distribuídos sob a [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).

Envie apenas o que você tem o direito de compartilhar. Não inclua material copiado de fontes com licença incompatível.

## Convivência

Trate todos com respeito e paciência. Quem contribui pode ser professor e nunca ter programado, e essa pessoa é tão bem-vinda quanto qualquer outra. Critique ideias, nunca pessoas.

Assédio, discriminação e ataques pessoais não são aceitos. O mantenedor pode remover comentários e bloquear quem desrespeitar essas regras.

Para avisar sobre um comportamento desrespeitoso sem expor ninguém, escreva para contato@pospor.com.

## In English

Issues and pull requests in English are welcome, and the guidelines above apply to them. In short: reuse existing software before writing new code, keep one app per task, keep everything working offline, add no telemetry, keep accessibility working, and never require a terminal for everyday use. All user-facing text must be in Brazilian Portuguese. If you are not comfortable writing it, say so in your pull request and someone will help. You can also write to contato@pospor.com, and security issues go there instead of a public issue (see [SECURITY.md](SECURITY.md)). By contributing, you agree to license code under GPL-3.0-or-later and documentation, lesson plans and artwork under CC BY-SA 4.0.
