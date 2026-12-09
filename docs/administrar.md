# Central da Escola

A Central da Escola reúne as configurações do computador em uma janela só. Ela fica no menu, em **Configurações > Central da Escola**, e aparece só na conta do adulto. As contas das crianças e dos alunos não mostram a Central, nem as ferramentas de controle remoto (Veyon e X11VNC), nem as configurações que valem para o computador todo, como rede, impressoras e tela de entrada.

Olhar as configurações não pede senha. Para mudar alguma coisa, a Central pede a senha do adulto e a guarda por alguns minutos, para você fazer várias mudanças seguidas.

## Contas e modo

O **modo escola** é para computadores que muitos alunos usam: as contas dos alunos voltam ao estado original a cada entrada. O **modo casa** é para o computador da família. Ao trocar o modo, as contas mudam de nome junto (por exemplo, "Alunos do Fundamental" vira "Crianças"). No modo casa, o Veyon fica desligado, e um computador de aluno deixa de aceitar a chave do professor. Ele também some do menu e da Central, em todas as contas. Ao voltar para o modo escola, ele continua desligado até alguém importar de novo a chave do professor. No computador do professor, que guarda a chave, basta rodar `sudo tabula-veyon professor`.

No modo escola, todas as contas compartilhadas têm filtro de sites (a não ser que você desligue o filtro inteiro) e não há tempo de tela. O que você escolheu no modo casa (uma conta sem filtro, um limite de tempo) fica guardado e volta a valer se o computador voltar para o modo casa. Antes de trocar o modo, a Central mostra o que muda.

Cada faixa de idade tem uma conta sem senha. Para criar a conta que falta, clique em **Criar conta** ao lado dela. As contas podem ser acrescentadas, mas a Central não apaga nenhuma.

## Laboratório

No modo escola, as contas dos alunos voltam ao modelo a cada entrada. Só a pasta "Meus Trabalhos" é mantida.

Para mudar o modelo de uma conta (por exemplo, para deixar atalhos na área de trabalho):

1. Entre na conta do aluno e arrume do jeito que quiser.
2. Saia da conta.
3. Entre na sua conta, abra a Central, vá em **Laboratório** e clique em **Guardar a arrumação atual como modelo** ao lado da conta.

O modelo guarda o Firefox da conta como ele ficou, com o histórico, os favoritos, os sites em que alguém entrou e as senhas salvas. Por isso, ao arrumar a conta, não entre em sites com a sua senha nem salve senhas no Firefox. As abas abertas ou fixadas no Firefox não fazem parte do modelo. Para deixar sites à mão dos alunos, use os favoritos.

Um modelo salvo antes desta versão não tem os atalhos de acessibilidade. Para incluí-los, entre na conta do aluno, abra **Configurações > Teclado**, vá na aba **Atalhos de aplicativos** e clique em **Restaurar padrão**. Isso também apaga os atalhos que você tenha criado nessa conta. Depois, salve o modelo de novo.

## Filtro de sites

As contas das crianças e dos alunos usam o AdGuard DNS Família, que bloqueia sites adultos e deixa a busca segura sempre ligada em buscadores como Google, Bing e Yandex, no YouTube e em outros sites que têm busca segura. A conta do adulto não tem filtro.

O interruptor em **Filtro de sites** liga e desliga o filtro de todas essas contas. O filtro continua desligado depois de reiniciar o computador, até alguém ligar de novo.

Em **Filtro de sites** você também pode bloquear sites ou liberar sites que o AdGuard bloqueia. As listas valem para todas as contas com filtro deste computador, e cada site vale também para os endereços que terminam nele: bloquear exemplo.com.br bloqueia www.exemplo.com.br. Dá para colar o endereço direto da barra do navegador. Buscadores como Google, Bing e Yandex, o YouTube e outros sites que têm busca segura não podem ser liberados, porque isso desligaria a busca segura.

No modo casa, cada conta tem sua chave: dá para tirar o filtro de uma conta, e aí as listas também deixam de valer para ela. Essas contas não têm senha, então qualquer pessoa que abrir a conta sem filtro, inclusive outra criança, navega sem filtro. No modo escola, todas as contas compartilhadas têm filtro. A Central mostra as escolhas guardadas do modo casa, que voltam a valer se o computador voltar para o modo casa.

Um site bloqueado pelas listas mostra a página "Servidor não encontrado". Um site bloqueado pelo AdGuard mostra a página de aviso do AdGuard ou um alerta de segurança. Um navegador já aberto pode levar cerca de um minuto para perceber uma mudança.

Programas de VPN passam por fora do filtro. Extensões de proxy ou VPN do Firefox também passariam, por isso as contas das crianças e dos alunos não instalam extensões nem mudam o proxy do Firefox (veja "Firefox nas contas das crianças e dos alunos", mais abaixo).

## Tempo de tela

No modo casa, a Central da Escola pode dar um limite diário às contas das crianças (Crianças pequenas e Crianças). O limite é o mesmo todos os dias e recomeça à meia-noite. Quando o tempo acaba, a sessão fecha, o que não foi salvo se perde e volta a tela de entrada. Antes disso aparecem avisos na tela quando faltam 1 hora, 30, 10 e 5 minutos, como "Faltam 0 horas, 4 minutos e 59 segundos", e uma contagem final. A criança não vê aviso ao entrar nem quando você põe um limite com ela usando o computador: o primeiro aviso é o da próxima marca. Crianças que ainda não leem não entendem os avisos: combine o tempo com elas ou fique por perto quando estiver acabando. Se a criança entrar de novo sem tempo, a sessão fecha outra vez em cerca de um minuto.

Para dar mais tempo só hoje, aumente o limite na Central e volte ao valor de antes amanhã. Se diminuir o limite no mesmo dia e a criança já tiver usado esse tempo, a sessão dela fecha em cerca de um minuto. A Central não mostra quanto tempo ainda resta.

O limite vale para a conta, seja qual for a criança que entrar nela. As contas não têm senha: uma criança cujo tempo acabou pode abrir outra conta sem limite, como a dos adolescentes. Enquanto o limite vale, a conta não consegue entrar pelos terminais de texto (Ctrl+Alt+F1 a F6).

O computador acerta o relógio sozinho quando tem internet. Sem internet, quem mexer no relógio da placa-mãe consegue ganhar tempo. Se isso preocupa, ponha uma senha na configuração da placa-mãe (BIOS/UEFI).

No modo escola não há limite. Os limites salvos ficam guardados, aparecem na página e voltam a valer se o computador voltar ao modo casa.

Não mude os limites pelas ferramentas do próprio timekpr: a Central e o `tabula-tempo-aplicar` substituem o que elas gravarem.

## Acessibilidade

A Central da Escola liga recursos de acessibilidade em cada conta, inclusive na sua: leitor de tela (com a voz Letícia), teclado virtual, alto contraste, texto maior e letra para dislexia (OpenDyslexic). O recurso começa sozinho quando alguém entra na conta, sem senha. Isso vale também para a conta das crianças pequenas, que entra direto, sem passar pela tela de entrada.

A escolha fica guardada no computador, fora da pasta da conta. Por isso ela continua valendo no modo laboratório, que apaga o que os estudantes mudam a cada entrada. Como as contas compartilhadas não têm senha, a escolha vale para quem abrir a conta naquele computador: no laboratório, ligue no computador onde o estudante senta. A mudança vale a partir da próxima entrada na conta.

Na tela de entrada, o menu Acessibilidade liga o leitor de tela e o teclado virtual para todas as contas deste computador, até alguém desligar lá. A página Acessibilidade mostra quando isso acontece e tem um botão para desligar.

Os atalhos de teclado e o que cada recurso faz estão no [guia de acessibilidade](acessibilidade.md). Depois de `sudo apt purge tabula-acessibilidade`, os atalhos continuam nas contas que alguém já usou neste computador, mas não fazem nada. Para tirá-los de uma conta, entre nela, abra **Configurações > Teclado**, vá na aba **Atalhos de aplicativos** e clique em **Restaurar padrão**.

## Extras

Leituras e programas que não vêm no Tabula ficam na página **Extras**, que tem duas abas. Nada é instalado até você escolher, e cada item precisa de internet para baixar.

- **Leitura**: obras de consulta em português que funcionam sem internet. Depois de instalada, cada uma aparece no menu e abre no Firefox. O filtro de sites da conta continua valendo.
  - **Wikipédia: artigos mais lidos**: os artigos mais lidos da Wikipédia, em versão resumida e com imagens pequenas (cerca de 150 MB). No menu, aparece como **Wikipédia (mais lidos)**.
  - **Wikipédia: todos os artigos**: todos os artigos da Wikipédia em português, só com a introdução de cada um e com imagens pequenas (cerca de 1,6 GB). No menu, aparece como **Wikipédia (todos os artigos)**.
  - **Vikidia**: enciclopédia escrita para crianças e adolescentes (cerca de 20 MB). A edição em português ainda tem poucos artigos, cerca de 4.900.
  - **Wikcionário**: dicionário com significados e traduções, sem imagens (cerca de 350 MB).
  - **Wikilivros**: livros didáticos e manuais escritos em colaboração (cerca de 160 MB).

  As leituras aparecem no menu das contas do Fundamental e do Médio e na do adulto, menos o Wikilivros, que fica fora do menu do Fundamental. As crianças pequenas não veem nenhuma delas. Juntas, as cinco ocupam cerca de 2,3 GB.
- **Programas**, em grupos:
  - **Para o professor**: a ajuda do LibreOffice em português, que funciona sem internet, e o Xournal++, para escrever à mão em PDFs. Esse grupo só aparece no modo escola. Num computador em modo casa ele fica fora da lista, a não ser que já esteja instalado: aí ele continua lá, para você poder removê-lo.
  - **Criar**: Audacity para gravar áudio, Drawing para desenhar e MuseScore para partituras.
  - **Programar**: o Geany, um editor de código simples.
  - **Ciências e matemática**: KBruch para frações, Kalzium com a tabela periódica e Step para simular física. Esses aparecem também no menu do Fundamental.

Cada item mostra o tamanho e em quais menus vai aparecer. A barra de andamento acompanha o download. Se a internet cair no meio, o que já veio fica guardado, e clicar em **Instalar** de novo continua de onde parou. **Remover** tira o item do computador, para todas as contas.

O botão **Baixar todos**, acima das abas, instala um depois do outro todos os itens das duas abas que ainda não estão instalados. A senha de administrador é pedida uma vez só. Antes de começar, a Central mostra o tamanho de cada item, o total e os avisos de memória, e pede confirmação. Se o espaço livre no disco for menor que o total mais 1 GB, nada é baixado: a Central mostra quanto espaço é necessário e quanto há livre. Nesse caso, libere espaço no disco ou instale os itens um de cada vez. Se um item não puder ser instalado, por exemplo porque a internet caiu, os outros continuam. No fim, a Central mostra o que foi instalado e, para cada item que ficou de fora, o motivo. Clicar em **Baixar todos** de novo tenta só o que faltou. O botão só aparece enquanto houver algum item para instalar.

Em computadores pequenos, um item pode mostrar um aviso com o motivo, mas continua podendo ser instalado. O aviso de disco aparece quando o espaço livre é menor que o tamanho do item mais 1 GB, uma folga para as bibliotecas que alguns programas trazem e para as atualizações automáticas. O aviso de memória aparece em **Criar** e **Ciências e matemática** quando o computador tem 3 GB de memória ou menos: esses programas trazem bibliotecas grandes (de 400 a 600 MB a mais no disco) e deixam um computador assim mais lento.

As leituras vêm dos servidores do Kiwix, e o Tabula confere cada arquivo antes de instalar. Numa escola com internet fraca, baixe os arquivos uma vez em outro computador, em [download.kiwix.org](https://download.kiwix.org/zim/), e use **Instalar de um arquivo** em cada computador, a partir de um pendrive. Procure o arquivo mais recente de cada leitura:

| Leitura | Pasta | Começo do nome do arquivo |
| --- | --- | --- |
| Wikipédia: artigos mais lidos | `wikipedia` | `wikipedia_pt_top_mini` |
| Wikipédia: todos os artigos | `wikipedia` | `wikipedia_pt_all_mini` |
| Vikidia | `vikidia` | `vikidia_pt_all_maxi` |
| Wikcionário | `wiktionary` | `wiktionary_pt_all_nopic` |
| Wikilivros | `wikibooks` | `wikibooks_pt_all_maxi` |

Deixe também no pendrive o arquivo `.sha256` que o Kiwix publica ao lado de cada um, para o Tabula conferir o arquivo.

Na primeira vez que a conta do adulto entra com internet, aparece uma janela **Extras recomendados** com os itens que ainda não estão instalados (no modo casa, sem o grupo Para o professor). Ela só aparece uma vez e não instala nada sozinha.

## Firefox nas contas das crianças e dos alunos

Nas contas do Fundamental e do Médio, o Firefox abre numa página do Tabula com alguns sites para estudar. A página fica no próprio computador e abre mesmo sem internet. Essas contas não conseguem trocar a página inicial. Elas e a conta das crianças pequenas também não conseguem abrir as configurações avançadas (about:config), e a nova aba delas não mostra atalhos de sites. A janela privativa continua disponível, e o filtro de sites, quando está ligado, vale nela também.

Nessas três contas, o Firefox também não instala extensões e não deixa mudar o proxy nas configurações de conexão. Uma extensão de proxy ou VPN, ou um proxy configurado no Firefox, passaria por fora do filtro de sites. Pelo mesmo motivo, a VPN do próprio Firefox fica desligada, e a sincronização com uma conta Mozilla não traz extensões. Quem tenta instalar uma extensão vê o aviso de que a instalação foi desativada pelo administrador. A página Extensões e temas (about:addons) também não mostra extensões recomendadas nem a busca por mais extensões. Extensões que já estavam instaladas nessas contas continuam lá: para tirar, entre na conta e remova em Extensões e temas (about:addons).

Se a escola precisa de um proxy para chegar à internet, configure-o na política Proxy do arquivo de políticas do Firefox (/etc/firefox-esr/policies/policies.json). Ela vale para todas as contas, e as contas das crianças e dos alunos não conseguem mudá-la. Um proxy que alguém tenha configurado antes no Firefox dessas contas deixou de valer: se a rede só chega à internet por ele, essas contas ficam sem internet no Firefox até você passar o proxy para a política Proxy.

A conta do adulto usa o Firefox sem essas travas. Em todas as contas, a nova aba não mostra notícias nem conteúdo patrocinado.

Em todas as contas, o Firefox tem o botão do VLibras na barra de ferramentas, inclusive nas contas que não instalam extensões, porque quem instala o VLibras é o próprio Tabula. Quem não quiser pode desativar a extensão em Extensões e temas (about:addons); nas contas do modo laboratório ela volta na próxima entrada. Se você mudou o arquivo de políticas do Firefox (/etc/firefox-esr/policies/policies.json), a atualização automática mantém o seu arquivo e o VLibras não aparece: compare com a versão nova (policies.json.dpkg-dist).

Essas travas evitam mudanças por engano e fecham os caminhos mais conhecidos para fugir do filtro dentro do Firefox, mas não seguram quem sabe contorná-las pelo terminal, por endereços internos do Firefox ou mexendo nos arquivos da conta. O filtro de sites vale para a conta inteira, em qualquer programa, mas programas de VPN passam por fora dele.

## Atualizações

O computador instala sozinho, todo dia, as atualizações de segurança e as correções do Tabula. A página **Atualizações** mostra:

- a versão do Tabula e a linha de correções que o computador segue (por exemplo, 0.3);
- até quando essa linha recebe correções, quando a próxima versão já tiver saído;
- a data da última atualização automática;
- um aviso quando alguma atualização precisa reiniciar o computador.

O botão **Procurar atualizações agora** faz a busca na hora, em segundo plano. Uma versão nova do Tabula (por exemplo, da 0.3 para a 0.4) nunca entra sozinha: ela vai ser oferecida nesta página, nas férias de janeiro.

## Sala de aula (Veyon)

Mostra se este é o computador do professor, um computador de aluno ou se o Veyon está desligado. O pendrive de laboratório configura isso na instalação. Para mudar à mão, veja o guia [Acompanhar a turma com o Veyon](veyon.md). No modo casa, o Veyon fica sempre desligado e esta página não aparece.

## Relatar um problema

Esta página monta um arquivo de texto curto sobre o computador: a versão e as configurações do Tabula (incluindo quantos sites há nas listas do filtro e os limites de tempo de tela), a imagem usada na instalação, as peças do computador, os serviços com erro e, para cada uma das últimas dez vezes em que o computador foi ligado, se ele foi desligado normalmente e quantos erros do kernel foram registrados. O arquivo não leva documentos, sites visitados, os endereços das listas, o texto das mensagens de erro nem senhas. O texto aparece inteiro na tela antes de você salvar.

Escolha onde salvar (um pendrive ou a área de trabalho), clique em **Salvar relatório** e entregue o arquivo a quem cuida dos computadores, contando o que aconteceu.

Para avisar o projeto Tabula de um problema no próprio sistema, mande o arquivo para contato@pospor.com.

## Pelo terminal

As mesmas tarefas funcionam no terminal, com a senha do adulto. Elas servem quando a Central não abre ou para quem prefere comandos. Se a Central estiver aberta, ela mostra a mudança logo em seguida. O `tabula-conteudo listar` mostra todos os extras, inclusive os que a Central esconde no modo casa.

```bash
sudo tabula-configurar --listar                # contas existentes
sudo tabula-configurar --contas medio          # criar a conta dos adolescentes
sudo tabula-configurar --modo casa             # mudar o modo (escola ou casa)
sudo tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental
sudo tabula-filtro-aplicar --estado            # quais contas têm filtro
sudo tabula-filtro-listas bloquear exemplo.com.br      # bloquear um site
sudo tabula-filtro-listas liberar escola.exemplo.org   # liberar um site
sudo tabula-filtro-listas remover exemplo.com.br       # tirar das listas
/usr/sbin/tabula-filtro-listas listar                  # ver as listas
sudo tabula-filtro-aplicar --conta alunos-medio desligar   # modo casa: conta sem filtro
sudo tabula-tempo-aplicar --definir criancas 60        # modo casa: 60 minutos por dia
sudo tabula-tempo-aplicar --remover criancas           # tirar o limite
/usr/sbin/tabula-tempo-aplicar --estado                # limites em uso
sudo tabula-acessibilidade-aplicar --conta criancas leitor ligar
sudo tabula-acessibilidade-aplicar --conta criancas leitor desligar
sudo tabula-acessibilidade-aplicar --tela-de-entrada desligar
/usr/sbin/tabula-acessibilidade-aplicar --estado
tabula-central --relatorio > relatorio.txt     # o relatório, sem abrir a janela
tabula-conteudo listar                         # extras e quais estão instalados
sudo tabula-conteudo instalar wikipedia        # baixar a Wikipédia (artigos mais lidos)
sudo tabula-conteudo instalar vikidia wikcionario wikilivros   # vários, um depois do outro
sudo tabula-conteudo instalar wikipedia --de /media/pendrive/wikipedia_pt_top_mini_2026-10.zim
sudo tabula-conteudo remover programas-criar   # tirar um grupo de programas
```

Os nomes das contas são `criancas`, `alunos-fundamental` e `alunos-medio`. Os recursos de acessibilidade são `leitor`, `teclado`, `contraste`, `texto-grande` e `dislexia`.

## Aplicativos do modo Infantil

A lista de aplicativos do modo Infantil fica em `/usr/share/tabula/infantil/aplicativos.conf`. Para mudá-la neste computador, copie o arquivo para `/etc/tabula/infantil/aplicativos.conf` e edite a cópia. As instruções estão no próprio arquivo.
