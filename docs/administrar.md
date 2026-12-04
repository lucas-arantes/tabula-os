# Contas, modos e filtro

Estas tarefas usam o Terminal e pedem a senha do adulto. Na versão final, elas vão ficar na Central da Escola.

## Contas e modo

O Tabula cria uma conta sem senha para cada faixa de idade escolhida na instalação. Para ver quais existem:

```bash
sudo tabula-configurar --listar
```

Para acrescentar uma conta, por exemplo a dos adolescentes:

```bash
sudo tabula-configurar --contas medio
```

Para mudar o modo do computador, use `--modo escola` ou `--modo casa`. O nome das contas e o modo laboratório mudam junto.

## Modo laboratório

No modo escola, as contas dos alunos voltam ao estado original a cada entrada. Só a pasta "Meus Trabalhos" é mantida.

Para guardar uma arrumação feita na conta de um aluno (por exemplo, atalhos na área de trabalho) como o novo estado original, entre na conta, arrume, saia e rode:

```bash
sudo tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental
```

Os nomes das contas são `criancas`, `alunos-fundamental` e `alunos-medio`.

## Filtro de sites

As contas das crianças e dos alunos usam o AdGuard DNS Família, que bloqueia sites adultos e liga a busca segura no Google, no Bing e no YouTube. A conta do adulto não tem filtro. Para ver quais contas estão filtradas:

```bash
sudo tabula-filtro-aplicar --estado
```

## Aplicativos do modo Infantil

A lista de aplicativos do modo Infantil fica em `/usr/share/tabula/infantil/aplicativos.conf`. Para mudá-la neste computador, copie o arquivo para `/etc/tabula/infantil/aplicativos.conf` e edite a cópia. As instruções estão no próprio arquivo.
