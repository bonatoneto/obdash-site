#!/usr/bin/env python3
"""Monta o site do OBDash nos cinco idiomas.

    python3 gerador/gerar.py              escreve as páginas na raiz do repositório
    python3 gerador/gerar.py --em PASTA   escreve em outra pasta, para testar

Não precisa instalar nada. O que cada arquivo guarda está no README.
"""
import argparse, base64, hashlib, html, json, re, shutil, struct, sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
SITE = 'https://obdash.com.br'
APP = '6851353993'
EMAIL = 'joao.bonato@pergamo-consulting.com'
IDIOMAS = ['pt', 'en', 'es', 'fr', 'de']
LANG = {'pt': 'pt-BR', 'en': 'en', 'es': 'es', 'fr': 'fr', 'de': 'de'}
OG = {'pt': 'pt_BR', 'en': 'en_US', 'es': 'es_LA', 'fr': 'fr_FR', 'de': 'de_DE'}
NOME = {'pt': 'Português', 'en': 'English', 'es': 'Español', 'fr': 'Français', 'de': 'Deutsch'}
GUIAS = ['comparativo', 'adaptador', 'luz', 'cronometro', 'turbo']
# Guias que não existem nos cinco idiomas. A comparação usa preços e notas da App Store do Brasil, e o do turbo ainda não foi traduzido.
SO_EM = {'comparativo': ['pt'], 'turbo': ['pt']}
TEXTOS = ['suporte', 'politica', 'politica-android']  # o texto vem dos apps, com a aparência de texto.css
PAGINAS = ['inicial'] + TEXTOS + GUIAS
# No ar para a ficha da Google Play e para o app, mas fora do mapa do site e do llms.txt até o app Android sair na loja.
SEM_DIVULGAR = ['politica-android']
MESES = {
    'pt': 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(),
    'en': 'January February March April May June July August September October November December'.split(),
    'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
    'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
    'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
}

ler = lambda *p: AQUI.joinpath(*p).read_text(encoding='utf-8')
attr = lambda s: html.escape(re.sub(r'<[^>]+>|&shy;', '', s), quote=True)
LOJA = json.loads(ler('loja.json'))
T = {i: json.loads(ler('textos', i + '.json')) for i in IDIOMAS}


def ler_guia(nome, i):
    cabeca, corpo = ler('guias', f'{nome}.{i}.html').split('\n---\n', 1)
    return {**dict(l.split(': ', 1) for l in cabeca.splitlines()), 'corpo': corpo}


def idiomas(pagina):
    return SO_EM.get(pagina, IDIOMAS)


def guias(i):
    return [g for g in GUIAS if i in idiomas(g)]


G = {i: {g: ler_guia(g, i) for g in guias(i)} for i in IDIOMAS}


def caminho(pagina, i):
    """Endereço da página dentro do site. Os de suporte e política não mudam: o app aponta para eles."""
    if pagina == 'inicial':
        return '/' if i == 'pt' else f'/{i}/'
    if pagina in GUIAS:
        return '/' + G[i][pagina]['url']
    return '/' + {'politica': 'politica-de-privacidade', 'politica-android': 'politica-de-privacidade-android'}.get(pagina, pagina) + ('' if i == 'pt' else '-' + i) + '.html'


def preenche(modelo, valores):
    """Troca {{chave}} pelo valor. Chave que não existe interrompe a geração."""
    def troca(m):
        if m[1] not in valores:
            sys.exit(f'Falta o valor de {{{{{m[1]}}}}}')
        return str(valores[m[1]])
    return re.sub(r'\{\{([\w.:-]+)\}\}', troca, modelo)


def frances(texto):
    """Em francês, ':', ';', '?', '!' e as aspas ficam presos à palavra, sem quebrar a linha antes deles."""
    partes = re.split(r'(<[^>]*>)', texto)
    for n in range(0, len(partes), 2):
        partes[n] = re.sub(r' (?=[:;?!»])', '\u00a0', partes[n]).replace('« ', '«\u00a0')
    return ''.join(partes)


def juntos(texto):
    """0–100, 9,20 s, 40 km/h e parecidos não quebram de linha no meio."""
    partes = re.split(r'(<[^>]*>)', texto)
    for n in range(0, len(partes), 2):
        partes[n] = re.sub(r'±?\d[\d.,]*(?:–\d+)? (?:km/h|kPa|bar|s|m)\b|\d+–\d+', r'<span class="j">\g<0></span>', partes[n])
    return ''.join(partes)


def numero(i, x, casas=0):
    """Igual ao toLocaleString do navegador, para o painel não mudar de forma quando o JavaScript assume."""
    s = f'{x:,.{casas}f}'
    milhar = {'en': ',', 'fr': '\u202f', 'es': '' if x < 10000 else '.'}.get(i, '.')
    return s if i == 'en' else s.replace(',', 'M').replace('.', ',').replace('M', milhar)


def data_extensa(i, iso):
    a, m, d = map(int, iso.split('-'))
    mes = MESES[i][m - 1]
    return {'pt': f'{d} de {mes} de {a}', 'es': f'{d} de {mes} de {a}', 'en': f'{mes} {d}, {a}',
            'fr': f'{"1er" if d == 1 else d} {mes} {a}', 'de': f'{d}. {mes} {a}'}[i]


def tamanho_webp(arquivo):
    b = arquivo.read_bytes()[:30]
    if b[12:16] != b'VP8 ':
        sys.exit(f'{arquivo}: o tamanho só é lido de WebP com perdas')
    return tuple(v & 0x3fff for v in struct.unpack('<HH', b[26:30]))


def tela(i, nome, alt, sizes, extra='loading="lazy" decoding="async"'):
    """Tela do app: AVIF no tamanho certo para o aparelho e WebP para quem não abre AVIF."""
    pasta = RAIZ / 'img/telas' / i
    larguras = sorted(int(p.stem.rsplit('-', 1)[1]) for p in pasta.glob(nome + '-*.avif'))
    reserva = next(pasta.glob(nome + '-*.webp'), None)
    if not larguras or not reserva:
        sys.exit(f'Falta a tela {nome} em {i}: rode gerador/imagens.mjs')
    l, a = tamanho_webp(reserva)
    base = f'/img/telas/{i}/{nome}'
    conjunto = ', '.join(f'{base}-{x}.avif {x}w' for x in larguras) if len(larguras) > 1 else f'{base}-{larguras[0]}.avif'
    s = f' sizes="{sizes}"' if len(larguras) > 1 else ''
    return (f'<picture><source type="image/avif" srcset="{conjunto}"{s}>'
            f'<img {extra} src="/img/telas/{i}/{reserva.name}" width="{l}" height="{a}" alt="{attr(alt)}"></picture>')


def baixar(i):
    """O selo da App Store ou, onde o app ainda não chegou, o aviso. Quem decide é o loja.json."""
    t = T[i]
    if LOJA[i]['na_loja']:
        l, a = re.search(r'width="([\d.]+)" height="([\d.]+)"', (RAIZ / f'img/selo-app-store-{i}.svg').read_text()).groups()
        return (f'<a class="selo" data-loja href="{LOJA[i]["endereco"]}"><img src="/img/selo-app-store-{i}.svg" '
                f'width="{round(float(l) * 1.35)}" height="{round(float(a) * 1.35)}" alt="{attr(t["selo"])}"></a>')
    return f'<p class="fora"><strong>{t["fora"][0]}</strong> {t["fora"][1]}</p>'


def titulo2(par, tag='h2'):
    return f'<{tag}>{par[0]} <b>{par[1]}</b></{tag}>'


# ---------- página inicial

def rastro():
    def curva(d):
        n = lambda x: f'{x:g}'
        return (f'M{n(50+d)} -10C{n(92+d)} 40 {n(96-d)} 90 {n(52+d)} 130S{n(4+d)} 190 {n(40-d)} 235S{n(100-d)} 290 {n(58+d)} 340'
                f'S{n(d)} 400 {n(44+d)} 440S{n(98-d)} 500 {n(50-d)} 545S{n(20+d)} 590 40 615')
    camadas = [(0, 90, .035), (0, 54, .05), (0, 28, .08), (0, 12, .16), (-2.5, 2, .5), (-1.2, 1.5, .7), (0, 3, .95), (1.4, 1.5, .6), (3, 2, .45), (4.4, 1, .5)]
    return ''.join(f'<path d="{curva(d)}" stroke-width="{w}" opacity="{o}"/>' for d, w, o in camadas)


def painel(i):
    p, n = T[i]['painel'], lambda x, c=0: numero(i, x, c)
    luz = ''.join(f'<i class="{"v" if k > 11 else "a" if k > 9 else ""}{" on" if k < 9 else ""}"></i>' for k in range(14))
    luz += ''.join(f'<span{" class=v" if k > 5 else ""}>{k}</span>' for k in range(7))
    return preenche(ler('modelos', 'painel.html'), {
        **p, 'alt': attr(p['alt']), 'luz': luz.replace(' class=v', ' class="v"').replace('class=" on"', 'class="on"').replace(' class=""', ''),
        'rpm': n(4670), 'vel': n(72), 'vboost': n(1.18, 2), 'var': n(35), 'v93': n(93), 'v14': n(14, 1), 'vrail': n(201), 'vcat': n(526), 'vpedal': n(100), 'vg': n(.38, 2)})


def ficha(i):
    """Linhas da ficha do app. A de onde baixar tem dois textos: com o app na loja do idioma e sem."""
    return [(x[0], x[1] if len(x) < 3 or LOJA[i]['na_loja'] else x[2]) for x in T[i]['ficha']['itens']]


def duvidas(i):
    return [x[:2] for x in T[i]['duvidas']['itens'] if len(x) < 3 or not LOJA[i]['na_loja']]


def inicial(i, datas):
    t = T[i]
    a = t['adaptador']
    # texto antes da tela, para o leitor de tela; o CSS alterna os lados
    secoes = ''.join(
        f'<section class="f" style="--c:var(--{s["cor"]})"><div class="w"><div class="t">{titulo2(s["h"])}'
        + ''.join(f'<p>{p}</p>' for p in s['p'])
        + (f'<p class="aviso">{s["aviso"]}</p>' if 'aviso' in s else '')
        + (f'<p><a class="ver" href="{caminho(s["guia"][0], i)}">{s["guia"][1]}</a></p>' if 'guia' in s else '')
        + f'</div><div class="img"><div class="fone{" deitado" if s["tela"].startswith("06") else ""}">'
        + tela(i, s['tela'], s['alt'], '(max-width:760px) 94vw, 600px' if s['tela'].startswith('06') else '(max-width:760px) 70vw, 312px')
        + '</div></div></div></section>\n' for s in t['secoes'])
    cor = {'ble': 'vd', 'classico': 'vs', 'wifi': 'vs', 'nao': 'am'}
    opcoes = ''.join(f'<label><input type="radio" name="tipo" id="t-{k}" value="{k}"{" checked" if k == "ble" else ""}>{v}</label>' for k, v in a['opcoes'].items())
    respostas = ''.join(f'<div class="r-{k}" style="--r:var(--{cor[k]})"><strong>{v[0]}</strong><p>{v[1]}</p></div>' for k, v in a['respostas'].items())
    perguntas = [f'<details{" open" if n == 0 else ""}><summary>{x[0]}</summary><p>{x[1]}</p></details>' for n, x in enumerate(duvidas(i))]
    meio = (len(perguntas) + 1) // 2
    return preenche(ler('modelos', 'inicial.html'), {
        'oque': t['oque'], 'h1a': t['h1'][0], 'h1b': t['h1'][1], 'abertura': t['abertura'], 'baixar': baixar(i), 'link_adaptador': t['link_adaptador'],
        **{'id_' + k: v for k, v in t['ids'].items()},
        'tras_e': tela(i, '05-falhas', '', '(max-width:760px) 28vw, 260px', 'decoding="async"'), 'tras_d': tela(i, '02-cidade', '', '', 'decoding="async"'),
        'painel': painel(i), 'legenda': t['painel']['legenda'], 'pausar': t['painel']['pausar'], 'mover': attr(t['painel']['mover']),
        'rastro': rastro(), 'secoes': secoes,
        'ad_h': titulo2(a['h']), 'ad_p': a['p'], 'ad_pergunta': a['pergunta'], 'ad_opcoes': opcoes, 'ad_respostas': respostas,
        'ad_passos': ''.join(f'<li><strong>{x[0]}</strong>{x[1]}</li>' for x in a['passos']), 'ad_sem': a['sem'],
        'ad_guia': f'<a class="ver" href="{caminho("adaptador", i)}">{a["guia"]}</a>',
        'pr_h': titulo2(t['privacidade']['h']), 'pr_p': t['privacidade']['p'], 'pr_link': f'<a href="{caminho("politica", i)}">{t["privacidade"]["link"]}</a>',
        'gu_h': t['guias']['h'], 'gu_p': t['guias']['p'], 'gu_cartoes': cartoes(i, guias(i), 'h3'),
        'fi_h': t['ficha']['h'], 'fi_p': t['ficha']['p'], 'fi_legenda': t['ficha']['legenda'],
        'fi_linhas': ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td></tr>' for a, b in ficha(i)),
        'fi_data': f'{t["guia"]["atualizado"]} <time datetime="{datas["mudou"]}">{data_extensa(i, datas["mudou"])}</time>',
        'du_h': t['duvidas']['h'], 'du_a': ''.join(perguntas[:meio]), 'du_b': ''.join(perguntas[meio:]),
        'fim': titulo2(t['fim'])})


# ---------- guias

def cartoes(i, lista, tag):
    return ''.join(f'<li style="--c:var(--{G[i][g]["cor"]})"><{tag}><a href="{caminho(g, i)}">{G[i][g]["curto"]}</a></{tag}><p>{G[i][g]["resumo"]}</p></li>' for g in lista)


def guia(nome, i, datas):
    g, t = G[i][nome], T[i]
    corpo = g['corpo'].replace('{{inicial}}', caminho('inicial', i))
    corpo = re.sub(r'\{\{guia:(\w+)\}\}', lambda m: caminho(m[1], i), corpo)
    quadro = lambda m: (f'<figure><div class="fone">{tela(i, m[1], m[2], "(max-width:760px) 70vw, 300px")}</div><figcaption>{m[3]}</figcaption></figure>')
    abre, *blocos = re.split(r'(?=<h2>)', corpo)
    partes = []
    for b in blocos:
        telas = ''.join(quadro(m) for m in re.finditer(r'\[\[tela (\S+) \| (.*?) \| (.*?)\]\]', b))
        texto = re.sub(r'\[\[tela .*?\]\]\n?', '', b).strip()
        partes.append(f'<section class="b{" com" if telas else ""}"><div class="t">{texto}</div>{telas}</section>')
    return preenche(ler('modelos', 'guia.html'), {
        'cor': g['cor'], 'trilha': attr(t['guia']['trilha']), 'inicio': t['guia']['inicio'], 'url_inicio': caminho('inicial', i), 'curto': g['curto'], 'h1': g['h1'],
        'por': t['guia']['por'], 'atualizado': t['guia']['atualizado'], 'iso': datas['mudou'], 'data': data_extensa(i, datas['mudou']),
        'abre': abre.strip(), 'blocos': '\n'.join(partes), 'leia': t['guia']['leia'], 'outros': cartoes(i, [x for x in guias(i) if x != nome], 'h3'),
        'chamada': titulo2(t['guia']['chamada']), 'chamada_p': t['guia']['chamada_p'], 'baixar': baixar(i),
        'conheca': f'<a href="{caminho("inicial", i)}">{t["guia"]["conheca"]}</a>'})


# ---------- dados estruturados: só o que a página mostra

def dados_estruturados(pagina, i, datas):
    organizacao = {'@type': 'Organization', '@id': SITE + '/#organizacao', 'name': 'OBDash', 'url': SITE + '/',
                   'logo': {'@type': 'ImageObject', 'url': SITE + '/img/icone-512.png', 'width': 512, 'height': 512}}
    url = SITE + caminho(pagina, i)
    if pagina == 'inicial':
        grafo = [organizacao, {'@type': 'WebSite', '@id': SITE + '/#site', 'name': 'OBDash', 'url': SITE + '/', 'inLanguage': [LANG[x] for x in IDIOMAS],
                               'publisher': {'@id': organizacao['@id']}}]
        if LOJA[i]['na_loja']:
            grafo.append({'@type': 'MobileApplication', '@id': url + '#app', 'name': 'OBDash', 'url': url, 'description': T[i]['descricao'], 'inLanguage': [LANG[x] for x in IDIOMAS],
                          'operatingSystem': 'iOS 17.0', 'countriesSupported': 'BR', 'sameAs': LOJA[i]['endereco'],
                          'featureList': [f'{a}: {b}' for a, b in ficha(i)[3:9]], 'applicationCategory': 'UtilitiesApplication', 'installUrl': LOJA[i]['endereco'],
                          'image': SITE + '/img/icone-512.png', 'publisher': {'@id': organizacao['@id']},
                          'screenshot': [f'{SITE}/img/telas/{i}/{next((RAIZ / "img/telas" / i).glob(x["tela"] + "-*.webp")).name}' for x in T[i]['secoes']],
                          'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': LOJA[i]['moeda']}})
        grafo.append({'@type': 'FAQPage', '@id': url + '#duvidas', 'url': url, 'inLanguage': LANG[i],
                      'mainEntity': [{'@type': 'Question', 'name': a, 'acceptedAnswer': {'@type': 'Answer', 'text': b}} for a, b in duvidas(i)]})
    elif pagina in GUIAS:
        g = G[i][pagina]
        limpo = html.unescape(re.sub(r'<[^>]+>|&shy;', '', g['h1']))
        grafo = [{'@type': 'Article', '@id': url + '#artigo', 'headline': limpo, 'description': g['descricao'], 'inLanguage': LANG[i], 'mainEntityOfPage': url,
                  'image': {'@type': 'ImageObject', 'url': f'{SITE}/img/compartilhar/{pagina}-{i}.jpg', 'width': 1200, 'height': 630},
                  'datePublished': datas['criada'], 'dateModified': datas['mudou'], 'author': {'@id': organizacao['@id']}, 'publisher': {'@id': organizacao['@id']}},
                 organizacao,
                 {'@type': 'BreadcrumbList', 'itemListElement': [
                     {'@type': 'ListItem', 'position': 1, 'name': T[i]['guia']['inicio'], 'item': SITE + caminho('inicial', i)},
                     {'@type': 'ListItem', 'position': 2, 'name': g['curto'], 'item': url}]}]
    else:
        return ''
    texto = json.dumps({'@context': 'https://schema.org', '@graph': grafo}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return f'<script type="application/ld+json">{texto}</script>\n'


# ---------- o que todas as páginas têm

def css(*nomes):
    s = re.sub(r'/\*.*?\*/', '', ''.join(ler('modelos', n + '.css') for n in nomes), flags=re.S)
    return re.sub(r'\s*\n\s*', '', s)


def com_fontes(estilo):
    """As fontes do título e do texto (21 KB) vão dentro da página: tudo já nasce com a letra certa e nada pula de lugar.
    O gzip desfaz o aumento do base64, então o peso na rede é quase o mesmo de baixar os dois arquivos."""
    for nome in ['ChakraPetch-Bold', 'Barlow-Medium']:
        f = base64.b64encode((RAIZ / f'fontes/{nome}.woff2').read_bytes()).decode()
        estilo = estilo.replace(f'url(/fontes/{nome}.woff2)', f'url(data:font/woff2;base64,{f})')
    return estilo


def js(*nomes):
    return re.sub(r'\n\s*', '\n', re.sub(r'/\*.*?\*/', '', ''.join(ler('modelos', n + '.js') for n in nomes), flags=re.S)).strip()


def dados_da_pagina(pagina, i):
    t = T[i]
    if pagina in GUIAS:
        g = G[i][pagina]
        return g['titulo'], g['descricao'], g['curto'], g['resumo']
    if pagina == 'inicial':
        return t['titulo'], t['descricao'], f'OBDash: {t["h1"][0][0].lower() if i != "de" else t["h1"][0][0]}{t["h1"][0][1:]} {t["h1"][1]}', t['compartilhar']
    d = t[pagina]
    return d['titulo'], d['descricao'], d['titulo'], d['descricao']


def monta(pagina, i, datas):
    t = T[i]
    eh_guia = pagina in GUIAS
    titulo, descricao, og_t, og_d = dados_da_pagina(pagina, i)
    url = SITE + caminho(pagina, i)
    tem = idiomas(pagina)
    outras = [f'<link rel="alternate" hreflang="{LANG[x]}" href="{SITE}{caminho(pagina, x)}">' for x in tem] if len(tem) > 1 else []
    if 'en' in tem:
        outras.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{caminho(pagina, "en")}">')
    cartao = f'{SITE}/img/compartilhar/{pagina if eh_guia else "inicial"}-{i}.jpg'
    if eh_guia:
        corpo, tipo = guia(pagina, i, datas), 'article'
    else:
        corpo = inicial(i, datas) if pagina == 'inicial' else ler('conteudo', f'{pagina}.{i}.html')
        tipo = 'website'
    if i == 'fr' and pagina not in TEXTOS:
        corpo = frances(corpo)
    if pagina not in TEXTOS:
        corpo = juntos(corpo)
    base = '' if pagina == 'inicial' else caminho('inicial', i)
    # onde a página não existe, o menu de idiomas leva à inicial
    idioma = lambda x: f'<li><a href="{caminho(pagina if x in tem else "inicial", x)}" lang="{LANG[x]}" hreflang="{LANG[x]}"{" aria-current=page" if x == i else ""}>{NOME[x]}</a></li>'.replace('=page', '="page"')
    r = t['rodape']
    valores = {
        'lang': LANG[i], 'titulo': html.escape(titulo, quote=False), 'descricao': attr(descricao), 'url': url, 'outras': '\n'.join(outras),
        'itunes': f'<meta name="apple-itunes-app" content="app-id={APP}">\n' if LOJA[i]['na_loja'] and pagina != 'politica-android' else '',
        'og_tipo': tipo, 'og_locale': OG[i], 'og_outros': '\n'.join(f'<meta property="og:locale:alternate" content="{OG[x]}">' for x in tem if x != i),
        'og_titulo': attr(og_t), 'og_descricao': attr(og_d), 'og_imagem': cartao, 'og_alt': attr(og_t),
        'css': css('comum', 'texto') if pagina in TEXTOS else com_fontes(css('comum', 'guia' if eh_guia else 'inicial')),
        'fontes': '' if pagina in TEXTOS else '<link rel="preload" href="/fontes/Barlow-Bold.woff2" as="font" type="font/woff2" crossorigin>\n',
        # começa a abrir as fontes antes de o texto existir, para a primeira imagem da página já sair com elas
        'cedo': '' if pagina in TEXTOS else '<script>document.fonts.forEach(f=>/R$/.test(f.family)||f.load())</script>\n',
        'dados': dados_estruturados(pagina, i, datas),
        'classe': 'guia' if eh_guia else pagina, 'cor': G[i][pagina]['cor'] if eh_guia else 'az', 'pular': t['pular'], 'inicio': caminho('inicial', i), 'logo': attr(t['logo']), 'menu': attr(t['menu']),
        'links': ''.join(f'<a href="{base}#{t["ids"][k]}">{t["menu_" + k]}</a>' for k in ['funcoes', 'adaptador', 'guias', 'duvidas']),
        'idioma': t['idioma'], 'nome_idioma': NOME[i], 'idiomas': ''.join(map(idioma, IDIOMAS)),
        'corpo': corpo, 'rodape_nome': attr(r['nome']), 'email': EMAIL, 'aviso1': r['avisos'][0], 'aviso2': r['avisos'][1],
        'rodape_guias': ''.join(f'<li><a href="{caminho(g, i)}">{G[i][g]["curto"]}</a></li>' for g in guias(i)),
        'rodape_app': ''.join(f'<li><a href="{caminho(p, i)}">{r[p]}</a></li>' for p in ['suporte', 'politica']),
        'guias': t['guias']['h'],
        'js': js('comum', 'inicial') if pagina == 'inicial' else js('comum'),
    }
    if i == 'fr':
        for k in ['aviso1', 'aviso2', 'rodape_guias']:
            valores[k] = frances(valores[k])
    return preenche(ler('modelos', 'base.html'), valores)


def datar(pagina, i, datas):
    """Guarda quando o texto da página mudou de verdade. Trocar menu, estilo ou endereço de imagem não conta."""
    if pagina in GUIAS:
        g = G[i][pagina]
        texto = g['h1'] + g['corpo']
    elif pagina == 'inicial':
        texto = json.dumps({k: v for k, v in T[i].items() if k not in (*TEXTOS, 'guia')}, ensure_ascii=False, sort_keys=True) + str(LOJA[i]['na_loja'])
    else:
        texto = ler('conteudo', f'{pagina}.{i}.html')
    marca = hashlib.sha256(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', texto)).strip().encode()).hexdigest()[:16]
    chave, hoje = caminho(pagina, i), date.today().isoformat()
    d = datas.setdefault(chave, {'criada': hoje, 'mudou': hoje, 'marca': marca})
    if d['marca'] != marca:
        d.update(mudou=hoje, marca=marca)
    return d


def llms():
    """Resumo em Markdown para assistentes de IA que procuram o /llms.txt. O Google ignora esse arquivo; tudo aqui também está nas páginas."""
    linhas = ['# OBDash', '']
    for i in ['en', 'pt']:
        linhas += ['> ' + T[i]['ficha']['p'], ''] if i == 'en' else ['## ' + T[i]['ficha']['h'], '', T[i]['ficha']['p'], '']
        linhas += [f'- {a}: {b}' for a, b in ficha(i)] + ['']
    for i in ['pt', 'en', 'es', 'fr', 'de']:
        linhas += [f'## {NOME[i]}', '']
        for pagina in ['inicial'] + guias(i) + ['suporte', 'politica']:
            titulo, descricao, *_ = dados_da_pagina(pagina, i)
            linhas.append(f'- [{titulo}]({SITE}{caminho(pagina, i)}): {descricao}')
        linhas.append('')
    return html.unescape(re.sub(r'<[^>]+>|&shy;', '', '\n'.join(linhas).replace('> ', '\0', 1))).replace('\0', '> ', 1)


def confere_letras(nome, pagina):
    letras = set(ler('caracteres.txt'))
    fora = {c for c in re.sub(r'<(style|script)\b.*?</\1>', '', pagina, flags=re.S) if c not in letras} - {'\xad'}
    if fora:
        print(f'aviso: {nome} usa {sorted(fora)}, que não está nas fontes. Ponha em gerador/caracteres.txt e rode gerador/fontes.mjs', file=sys.stderr)


def main():
    p = argparse.ArgumentParser(description='Monta o site do OBDash nos cinco idiomas.')
    p.add_argument('--em', type=Path, default=RAIZ, help='pasta de saída (padrão: a raiz do repositório)')
    p.add_argument('--loja', help='só para testar: idiomas em que o app está na loja, como "pt,en"')
    a = p.parse_args()
    if a.loja:
        if a.em.resolve() == RAIZ:
            sys.exit('--loja é só para teste: use junto com --em')
        for i in IDIOMAS:
            LOJA[i]['na_loja'] = i in a.loja.split(',')
    arq = AQUI / 'datas.json'
    datas = json.loads(arq.read_text()) if arq.exists() else {}
    paginas, mapa = 0, []
    for pagina in PAGINAS:
        for i in idiomas(pagina):
            c = caminho(pagina, i)
            saida = monta(pagina, i, datar(pagina, i, datas))
            confere_letras(c, saida)
            destino = a.em / (c.lstrip('/') + ('index.html' if c.endswith('/') else ''))
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(saida, encoding='utf-8')
            paginas += 1
            if pagina in SEM_DIVULGAR:
                continue
            tem = idiomas(pagina)
            outras = ''.join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{SITE}{caminho(pagina, x)}"/>' for h, x in [(LANG[x], x) for x in tem] + [('x-default', 'en')]) if len(tem) > 1 else ''
            mapa.append(f'<url><loc>{SITE}{c}</loc><lastmod>{datas[c]["mudou"]}</lastmod>{outras}</url>')
    (a.em / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(mapa) + '\n</urlset>\n', encoding='utf-8')
    (a.em / 'robots.txt').write_text(f'User-agent: *\nDisallow: /gerador/\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf-8')
    (a.em / 'llms.txt').write_text(llms(), encoding='utf-8')
    (a.em / '404.html').write_text(preenche(ler('modelos', '404.html'), {'css': css('comum', '404')}), encoding='utf-8')
    if a.em.resolve() == RAIZ:
        arq.write_text(json.dumps(datas, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    else:
        for d in ['img', 'fontes']:
            shutil.copytree(RAIZ / d, a.em / d, dirs_exist_ok=True)
    print(f'{paginas} páginas, sitemap.xml, robots.txt, llms.txt e 404.html em {a.em}')


if __name__ == '__main__':
    main()
