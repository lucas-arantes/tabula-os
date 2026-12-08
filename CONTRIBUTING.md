# Como contribuir com o Tabula

## Formas de contribuir

- Testar o Tabula em computadores reais, principalmente PCs antigos de escola (Positivo e semelhantes), e informar o que funcionou e o que não funcionou.
- Relatar, como professor, coordenador ou gestor, o que falta, o que causa confusão e o que atrapalha a aula.
- Melhorar as mensagens do sistema, a documentação e os guias para professores.
- Contribuir com ícones, telas, cores e acessibilidade.
- Programar em Python e GTK, empacotar para o Debian e trabalhar com live-build, Calamares ou a integração contínua.

## Pull requests e issues

Pull requests são bem-vindos. Ao abrir um pull request, preencha o modelo com a descrição da mudança e de como ela foi testada.

Antes de abrir uma issue, verifique se o assunto já foi relatado.

## Relatar um problema

Abra uma issue com:

- a versão do Tabula;
- o modelo do computador, a quantidade de memória e o tipo de disco (HD ou SSD);
- o que foi feito, o resultado esperado e o resultado obtido;
- se possível, uma foto ou captura da tela.

Não é necessário usar termos técnicos.

Quem não tem conta no GitHub pode enviar as mesmas informações para **contato@pospor.com**. O relatório gerado em **Relatar um problema**, na Central da Escola, já inclui a versão do Tabula e os componentes do computador; envie o arquivo junto.

Falhas de segurança não devem ser relatadas em issues públicas. Consulte [SECURITY.md](SECURITY.md).

## Critérios do projeto

Antes de escrever código novo, procura-se um programa existente que possa ser escolhido, configurado e documentado. Código novo é escrito apenas quando não há alternativa.

Cada tarefa tem um único aplicativo. Uma proposta de aplicativo novo deve explicar qual tarefa ele cobre e por que os aplicativos atuais não a atendem.

O sistema precisa funcionar bem com 2 GB de memória e disco HD, sem aparência antiquada, e precisa funcionar sem internet.

Mudanças que alteram o uso do sistema são lançadas nas férias de janeiro.

O Tabula não tem telemetria. Toda conexão de rede feita pelo sistema precisa de justificativa.

Leitor de tela, teclado virtual, alto contraste e navegação por teclado precisam continuar funcionando após cada mudança.

O sistema é feito para quem não tem conhecimento técnico. Uma tarefa que exige o terminal ainda não está pronta.

Os aplicativos vêm dos repositórios do Debian. Flatpak é usado apenas quando o aplicativo não existe no Debian ou está desatualizado. Snap não é usado.

## Textos do sistema

- Português do Brasil, tratando a pessoa por "você".
- Sem jargão: "aplicativos", e não "pacotes"; "atualizações", e não "upgrades".
- Toda mensagem de erro indica o que fazer em seguida.
- No perfil Infantil, os rótulos são escritos em CAIXA ALTA (letra bastão).

## Código

- `tools/lint.sh` executa as verificações de estilo e os testes automatizados usados na integração contínua.
- Prefira mudanças pequenas, uma por pull request.
- A mensagem do commit deve explicar por que a mudança foi feita, e não apenas o que mudou.
- Mensagens de commit e comentários podem ser escritos em português ou em inglês.

O Tabula segue o [Versionamento Semântico 2.0.0](https://semver.org/lang/pt-BR/). A versão fica no arquivo `VERSION`, e todos os pacotes do Tabula usam a mesma. Para alterá-la, edite o arquivo e execute `tools/versao.py --aplicar`.

## Licença das contribuições

Ao contribuir, você concorda que o código seja distribuído sob [GPL-3.0-or-later](LICENSE) e que documentação, planos de aula e arte sejam distribuídos sob [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).

Envie apenas o que você tem o direito de compartilhar. Não inclua material copiado de fontes com licença incompatível.

## Código de conduta

Nas issues, nos pull requests e em qualquer outro espaço do projeto:

- trate todas as pessoas com respeito, independentemente de sua experiência técnica;
- critique ideias, e não pessoas.

Não são aceitos:

- assédio, discriminação ou ataques pessoais;
- linguagem ofensiva ou de cunho sexual;
- divulgação de informações pessoais de outras pessoas sem autorização.

O descumprimento destas regras pode levar à remoção de comentários e ao bloqueio no projeto.

## In English

Issues and pull requests in English are welcome, and the guidelines and code of conduct above apply to them. In short: reuse existing software before writing new code, keep one app per task, keep everything working offline, add no telemetry, keep accessibility working, and never require a terminal for everyday use. All user-facing text must be in Brazilian Portuguese. Bug reports can also be sent to contato@pospor.com. Security issues must be reported privately (see [SECURITY.md](SECURITY.md)). By contributing, you agree to license code under GPL-3.0-or-later and documentation, lesson plans and artwork under CC BY-SA 4.0.
