# obdash.com.br

Site do OBDash, app de painel e scanner OBD2 para iPhone: [obdash.com.br](https://obdash.com.br).

São 37 páginas em português, inglês, espanhol, francês e alemão: inicial, suporte, política de privacidade do iPhone e do Android e três guias. O guia da pressão do turbo (`turbo`) e a comparação de apps (`comparativo`) existem só em português (`SO_EM`, em `gerar.py`). A comparação usa preços e notas da App Store do Brasil: confira os números de tempos em tempos e troque a data no texto. O GitHub Pages publica o que está na `main`, e o endereço vem do arquivo `CNAME`.

## Mudar alguma coisa

Não edite os arquivos `.html` da raiz e das pastas `guias`, `en`, `es`, `fr` e `de`: eles são montados pelo gerador. Mude em `gerador/` e rode, sem instalar nada:

```
python3 gerador/gerar.py
```

| O que mudar | Onde |
|---|---|
| Textos da inicial, ficha do app, menu, rodapé, títulos e descrições | `gerador/textos/<idioma>.json` |
| Guias | `gerador/guias/<guia>.<idioma>.html` |
| Suporte e política de privacidade | `gerador/conteudo/`. O texto vem do app: troque o conteúdo inteiro, sem editar aqui |
| Política do app Android | `gerador/conteudo/politica-android.<idioma>.html`, escrito por `scripts/gerar-politica.py` do repositório do app Android. Fica fora do mapa do site até o app sair na loja (`SEM_DIVULGAR`, em `gerar.py`) |
| Países em que o app já pode ser baixado | `gerador/loja.json` |
| Cores, formas e o painel animado | `gerador/modelos/` |

O gerador também escreve `sitemap.xml`, `robots.txt`, `llms.txt` (resumo para assistentes de IA) e `404.html`. A data de cada página, em `gerador/datas.json`, só muda quando o texto dela muda.

Para ver no computador antes de publicar:

```
python3 -m http.server 4180
```

e abra `http://localhost:4180`.

## Quando o app chegar a outro país

Em `gerador/loja.json`, troque `na_loja` para `true` no idioma e rode o gerador. O selo da App Store entra, e o aviso de que o app ainda não chegou sai. Para testar antes, sem mexer no site:

```
python3 gerador/gerar.py --em /tmp/teste --loja pt,en
```

## Buscadores e assistentes de IA

A ficha do app, em `ficha` nos textos, é o trecho que buscadores e assistentes mais usam para dizer o que é o OBDash. Quando preço, versão do iOS, países, idiomas ou funções mudarem, corrija a ficha e as dúvidas nos cinco idiomas: os dados estruturados e o `llms.txt` saem delas. Só entra o que o app faz hoje.

## Imagens, ícones e fontes

Só precisam ser refeitos quando a origem muda. Os scripts `imagens.mjs` (telas do app), `icones.mjs`, `fontes.mjs` e `compartilhar.mjs` (imagem que aparece ao mandar o link), em `gerador/`, usam os pacotes `sharp`, `subset-font` e `playwright`, instalados fora deste repositório. O comando de cada um está no começo do arquivo.

## Medir a divulgação

`obdash.com.br/?de=nome-da-campanha` leva o nome ao link da loja depois que `PT`, em `gerador/modelos/inicial.js`, receber o "provider token" dos links de campanha da App Store Connect. O site não usa ferramenta de análise, cookie nem arquivo de terceiros.
