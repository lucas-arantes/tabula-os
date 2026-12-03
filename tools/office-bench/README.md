# Comparação de suítes de escritório

Este teste decide qual suíte de escritório vem por padrão no Tabula: OnlyOffice ou LibreOffice. Ele roda em um computador com Tabula instalado, de preferência um PC de verdade com 4 GB de memória e disco HD, porque é nesse tipo de máquina que a diferença aparece.

## O que é medido

Cada medida é repetida cinco vezes em cada suíte:

- o tempo para abrir a suíte com o cache de disco vazio (início a frio) e logo depois de uma abertura anterior (início a quente);
- o tempo para abrir cada documento de exemplo e a memória usada pela suíte com o documento aberto (PSS);
- uma captura de tela de cada documento, para comparar com o PDF exportado do Microsoft Office.

Uma rodada separada (`--network`) registra todas as conexões de rede que a suíte tenta fazer ao abrir e ao carregar os documentos.

## Critério

O OnlyOffice vira o padrão se cumprir as quatro condições:

1. início a frio em até 20 segundos e em no máximo 1,5 vez o tempo do LibreOffice;
2. no máximo 1,2 GB de memória com um documento de exemplo aberto;
3. fidelidade igual ou melhor que a do LibreOffice nos documentos de exemplo;
4. nenhuma conexão de rede que não possa ser desligada.

Se alguma falhar, o padrão passa a ser o LibreOffice com a interface em abas.

## Documentos de exemplo

Coloque em uma pasta (por exemplo `amostras/`) documentos parecidos com os que uma escola usa no dia a dia:

- um plano de aula em `.docx`, com tabela, imagens, cabeçalho e rodapé;
- uma planilha de notas em `.xlsx`, com fórmulas, formatação condicional e um gráfico;
- uma apresentação em `.pptx` com cerca de 20 slides.

Para cada um, guarde junto o PDF exportado pelo Microsoft Office (`plano-de-aula.docx` e `plano-de-aula.pdf`). Depois do teste, compare as capturas de tela com esses PDFs para avaliar a fidelidade.

## Como rodar

```bash
tools/office-bench/instalar-suites.sh
```

```bash
tools/office-bench/bench.py --samples amostras/ --out resultados/
```

```bash
tools/office-bench/bench.py --samples amostras/ --out resultados/ --network
```

Durante o teste, não use o computador: ele abre e fecha as suítes sozinho. O comando `sudo` vai pedir sua senha, porque esvaziar o cache de disco exige permissão de administrador. Os resultados ficam em `resultados/`: um arquivo CSV por suíte, as capturas de tela e a lista de endereços de rede.
