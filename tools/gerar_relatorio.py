"""Gera o relatório PBIR do Projeto 1 (Service Desk) em pbip/ServiceDesk.Report.

Uso:
    python tools/gerar_relatorio.py

O relatório é código: layout, cores e formatação condicional ficam aqui, versionados e
reprodutíveis. Feche o Power BI Desktop antes de rodar (o script recria a pasta do relatório).

Design: moldura azul-marinho, tela branca, navegação lateral e cards cinza sem borda.
Regras de cor:
  - azul-marinho = valor medido; cinza tracejado = meta;
  - verde / âmbar / vermelho = status contra a meta, sempre com número ou ícone ao lado;
  - amarelo = item selecionado (segmentações).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBIP = ROOT / "pbip"
RP = PBIP / "ServiceDesk.Report"
DEF = RP / "definition"
BASE_THEME = RP / "StaticResources" / "SharedResources" / "BaseThemes" / "CY25SU11.json"

VSCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PSCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"

# Paleta ---------------------------------------------------------------------------------
NAVY, STEEL, SKY, ICE = "#274C77", "#6096BA", "#A3CEF1", "#E6F0F6"
YELLOW, CREAM = "#F3DE8A", "#FBF7E8"
CARD, WHITE = "#F4F4F6", "#FFFFFF"
INK, TXT = "#252423", "#575555"
GRID, AXIS, META = "#E1E4E8", "#C8CDD3", "#8A8A8A"
S1 = NAVY  # série única

W, H = 1280, 720                # unidades de desenho (16:9)
SCALE = 1.5                     # página final 1920 x 1080: posições, fontes e espessuras × 1,5
# propriedades em pixels/pontos que acompanham a escala da página
SCALED_PROPS = {"fontSize", "textSize", "radius", "rectangleRoundedCurve", "strokeWidth", "markerSize", "top",
                "bottom", "left", "right", "paddingUniform", "leftMargin", "weight", "gridHorizontalWeight",
                "gridlineThickness", "outlineWeight", "rowPadding"}


def scale_obj(o):
    """Multiplica pela escala os literais numéricos de SCALED_PROPS e os tamanhos 'Npt' dos textos."""
    if isinstance(o, list):
        for x in o:
            scale_obj(x)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in SCALED_PROPS and isinstance(v, dict) and "expr" in v and "Literal" in v["expr"]:
                val = v["expr"]["Literal"]["Value"]
                num, suf = float(val[:-1]), val[-1]
                new = round(num * SCALE) if suf == "L" else round(num * SCALE, 1)
                v["expr"]["Literal"]["Value"] = f"{int(new) if new == int(new) else new}{suf}"
            elif k == "textStyle" and isinstance(v, dict) and str(v.get("fontSize", "")).endswith("pt"):
                pt = round(float(v["fontSize"][:-2]) * SCALE, 1)
                v["fontSize"] = f"{int(pt) if pt == int(pt) else pt}pt"
            else:
                scale_obj(v)
NAV_X, NAV_W = 22, 122          # coluna de navegação
MX, MR = 160, 1256              # área de conteúdo
MW = MR - MX
GAP = 12


# Helpers de expressão ---------------------------------------------------------------------
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def s(v): return lit("'" + str(v).replace("'", "''") + "'")
def n(v): return lit(f"{v}D")
def i(v): return lit(f"{v}L")
def b(v): return lit("true" if v else "false")
def color(hexv): return {"solid": {"color": s(hexv)}}
def MF(name): return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": name}}
def CF(t, c): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
def mcolor(measure): return {"solid": {"color": {"expr": MF(measure)}}}


def ref(field):
    k = "Measure" if "Measure" in field else "Column"
    return f"{field[k]['Expression']['SourceRef']['Entity']}.{field[k]['Property']}"


def proj(field, label=None, active=False):
    k = "Measure" if "Measure" in field else "Column"
    p = {"field": field, "queryRef": ref(field), "nativeQueryRef": field[k]["Property"]}
    if active:
        p["active"] = True
    if label:
        p["displayName"] = label
    return p


def uid(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:20]


def cat_filter(t, c, values, how="User"):
    return {
        "name": uid("f", t, c, *values), "field": CF(t, c), "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "x", "Entity": t, "Type": 0}],
                   "Where": [{"Condition": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": c}}],
                       "Values": [[{"Literal": {"Value": v}}] for v in values]}}}]},
        "howCreated": how}


MAIN_PERIOD = [cat_filter("dim_date", "is_main_period", ["true"])]


# Formatação condicional (células de tabela/matriz) -----------------------------------------
def cf_back(field, color_measure):
    """Fundo da célula pela medida de cor (status)."""
    return {"properties": {"backColor": mcolor(color_measure)},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref(field)}}


def cf_font(field, color_measure):
    """Cor do texto da célula pela medida de cor (status)."""
    return {"properties": {"fontColor": mcolor(color_measure)},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref(field)}}


def data_bar(field, col=SKY):
    """Barra de dados na célula (magnitude), com o número visível."""
    return {"properties": {"dataBars": {
        "positiveColor": color(col), "negativeColor": color("#DC3C3D"), "axisColor": color(AXIS),
        "reverseDirection": b(False), "hideText": b(False)}},
        "selector": {"metadata": ref(field)}}


def container(title=None, bg=True, pad=(8, 8, 12, 12), fill=CARD, radius=14, header=None):
    o = {
        "background": [{"properties": {"show": b(bg), **({"color": color(fill), "transparency": n(0)} if bg else {})}}],
        # borda na mesma cor do fundo: mantém o canto arredondado sem desenhar contorno
        "border": [{"properties": {"show": b(bg), **({"color": color(fill), "radius": n(radius)} if bg else {})}}],
        "dropShadow": [{"properties": {"show": b(False)}}],
        "visualHeader": [{"properties": {"show": b(bg if header is None else header)}}],
        "title": [{"properties": {"show": b(bool(title)), **({
            "text": s(title), "fontColor": color(STEEL), "fontSize": n(11),
            "fontFamily": s("Segoe UI")} if title else {})}}],
        "padding": [{"properties": {"top": n(pad[0]), "bottom": n(pad[1]), "left": n(pad[2]), "right": n(pad[3])}}],
    }
    return o


# Página / visual -------------------------------------------------------------------------------
NAV_PAGES = [("visao_executiva", "Visão executiva"), ("sla_por_grupo", "SLA por grupo"),
             ("fluxo_incidente", "Fluxo do incidente"), ("ping_pong", "Ping-pong"),
             ("base_conhecimento", "Conhecimento"), ("sobre", "Sobre")]
GITHUB = "https://github.com/ferreiraiwill/portfolio-bi-01-service-desk"
LINKEDIN = "https://www.linkedin.com/in/ferreirawilson/"
LINKEDIN_IMG = "linkedin.svg"
# Ícone oficial do LinkedIn ("in" bug, cor #0A66C2); letras em branco por baixo do recorte
LINKEDIN_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="96" height="96">'
    '<rect x="1.2" y="1.2" width="21.6" height="21.6" fill="#FFFFFF"/>'
    '<path fill="#0A66C2" d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 '
    '2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 '
    '7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 '
    '2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 '
    '24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>')
COVER_IMG = "capa_fundo.svg"
# Fundo da capa (viewBox no tamanho de desenho, exportado em 1920 x 1080)
COVER_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1920" height="1080">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1B3659"/>
<stop offset=".55" stop-color="#25507F"/><stop offset="1" stop-color="#2C5C8E"/></linearGradient>
<radialGradient id="glow" cx="1060" cy="70" r="560" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#5584AE" stop-opacity=".55"/><stop offset="1" stop-color="#5584AE" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
<circle cx="11" cy="11" r="1" fill="{SKY}" fill-opacity=".22"/></pattern>
<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="dotmask"><rect width="720" height="720" fill="url(#fade)"/></mask>
<linearGradient id="spark" x1="80" x2="640" y1="0" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="{SKY}" stop-opacity="0"/><stop offset=".12" stop-color="{SKY}" stop-opacity=".6"/>
<stop offset=".8" stop-color="{SKY}" stop-opacity=".6"/><stop offset="1" stop-color="{SKY}" stop-opacity="0"/></linearGradient>
<clipPath id="right"><rect x="1201" y="0" width="80" height="720"/></clipPath>
<filter id="blur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="16"/></filter>
</defs>
<rect width="1280" height="720" fill="url(#bg)"/>
<rect width="1280" height="720" fill="url(#glow)"/>
<rect width="720" height="720" fill="url(#dots)" mask="url(#dotmask)"/>
<g fill="none" stroke="{SKY}" stroke-opacity=".13" stroke-width="1.5">
<circle cx="1240" cy="20" r="130"/><circle cx="1240" cy="20" r="190"/>
<circle cx="0" cy="720" r="190"/><circle cx="0" cy="720" r="260"/></g>
<circle cx="1300" cy="-40" r="300" fill="none" stroke="{YELLOW}" stroke-opacity=".6" stroke-width="2.5" clip-path="url(#right)"/>
<rect width="1280" height="4" fill="#2E4F73"/><rect width="80" height="4" fill="{YELLOW}"/>
<rect x="80" width="60" height="4" fill="{SKY}"/><rect x="140" width="40" height="4" fill="{STEEL}"/>
<rect x="58" y="134" width="4" height="138" rx="2" fill="{YELLOW}"/>
<polyline points="80,548 180,548 220,528 260,568 300,528 340,568 380,548 640,548" fill="none" stroke="url(#spark)" stroke-width="1.5"/>
<g fill="#2A5585" stroke="{SKY}" stroke-opacity=".75" stroke-width="1.2">
<circle cx="180" cy="548" r="3.5"/><circle cx="220" cy="528" r="3.5"/><circle cx="260" cy="568" r="3.5"/>
<circle cx="300" cy="528" r="3.5"/><circle cx="340" cy="568" r="3.5"/><circle cx="380" cy="548" r="3.5"/></g>
<circle cx="560" cy="548" r="11" fill="none" stroke="{YELLOW}" stroke-opacity=".35" stroke-width="1.5"/>
<circle cx="560" cy="548" r="5" fill="{YELLOW}"/>
<line x1="80" y1="596" x2="640" y2="596" stroke="{SKY}" stroke-opacity=".28"/>
<rect x="716" y="108" width="484" height="496" rx="18" fill="#08182B" fill-opacity=".5" filter="url(#blur)"/>
</svg>"""
HOVER, PRESS = CREAM, YELLOW  # estados dos botões: passar o mouse / clicar (amarelo = selecionado)


class Page:
    def __init__(self, name, display, extra=None):
        self.name, self.display, self.extra = name, display, extra or {}
        self.visuals = []
        self.z = 0

    def add(self, vtype, x, y, w, h, query=None, objects=None, cobj=None, sort=None, filters=None):
        self.z += 100
        v = {"visualType": vtype}
        if query:
            v["query"] = {"queryState": query}
            if sort:
                v["query"]["sortDefinition"] = {"sort": sort}
        if objects:
            v["objects"] = objects
        v["visualContainerObjects"] = cobj or container()
        scale_obj(v)
        v["drillFilterOtherVisuals"] = True
        d = {"$schema": VSCHEMA, "name": uid(self.name, self.z, vtype),
             "position": {"x": round(x * SCALE, 2), "y": round(y * SCALE, 2), "z": self.z,
                          "height": round(h * SCALE, 2), "width": round(w * SCALE, 2), "tabOrder": self.z},
             "visual": v}
        if filters:
            d["filterConfig"] = {"filters": filters}
        self.visuals.append(d)
        return d

    # moldura e navegação -------------------------------------------------------------------
    def frame(self, nav_slicers=(), back=False):
        # tela branca arredondada sobre o fundo azul-marinho da página
        self.add("textbox", 8, 8, W - 16, H - 16,
                 objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
                 cobj=container(fill=WHITE, radius=18, header=False, pad=(0, 0, 0, 0)))
        self.button(NAV_X - 6, 18, NAV_W + 14, 34, "Service Desk", page="capa", size=15, align="left",
                    font="Segoe UI Semibold", tooltip="Voltar à capa")
        self.text(NAV_X + 4, 50, NAV_W, 20, [[("Operação ServiceNow", 8, STEEL, "Segoe UI")]])
        y = 92
        if back:
            self.button(NAV_X, y, NAV_W, 30, "← Voltar", back=True)
            y += 44
        for name, label in NAV_PAGES:
            self.button(NAV_X, y, NAV_W, 30, label, page=name, current=(name == self.name))
            y += 36
        y += 14
        for spec in nav_slicers:
            self.slicer(NAV_X - 4, y, NAV_W + 8, 58, *spec)
            y += 64
        self.signature(NAV_X, 656, 26, 8.5, NAVY, NAV_W - 32)

    def image(self, x, y, w, h, item, url=None, tooltip=None):
        """Imagem registrada no relatório; com url, vira botão (ação 'Web URL')."""
        cobj = container(bg=False, header=False, pad=(0, 0, 0, 0))
        if url:
            cobj["visualLink"] = [{"properties": {"show": b(True), "type": s("WebUrl"), "webUrl": s(url),
                                                  "tooltip": s(tooltip or url), "showDefaultTooltip": b(False)}}]
        self.add("image", x, y, w, h, cobj=cobj, objects={
            "general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": item}}}}}],
            "imageScaling": [{"properties": {"imageScalingType": s("Fit")}}]})

    def vline(self, x, y, h, col, w=1.2):
        """Linha vertical fina (caixa de texto vazia preenchida)."""
        self.add("textbox", x, y, w, h,
                 objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
                 cobj=container(fill=col, radius=0, header=False, pad=(0, 0, 0, 0)))

    def signature(self, x, y, size, name_size, name_color, name_w):
        """Ícone do LinkedIn (botão para o perfil) | linha vertical da altura do ícone | nome do autor."""
        self.image(x, y, size, size, LINKEDIN_IMG, url=LINKEDIN, tooltip="Abrir o perfil no LinkedIn")
        gap = size * 0.3
        self.vline(x + size + gap, y, size, name_color)
        line_h = name_size * 1.9  # altura aproximada da linha de texto, para centralizar no ícone
        self.text(x + size + 2 * gap + 1.2, y + (size - line_h) / 2, name_w, line_h + 4,
                  [[("Wilson Ferreira", name_size, name_color, "Segoe UI Semibold")]])

    def button(self, x, y, w, h, label, page=None, current=False, back=False, size=10, align="center",
               font=None, base=None, fg=NAVY, hover=HOVER, press=PRESS, tooltip=None):
        """Botão de navegação com efeito de mouse: padrão → hover (creme) → clique (amarelo)."""
        base = base or (ICE if current else WHITE)
        font = font or ("Segoe UI Semibold" if current else "Segoe UI")

        def txt(state, col, f):
            return {"properties": {"text": s(label), "fontColor": color(col), "fontSize": n(size),
                                   "fontFamily": s(f), "horizontalAlignment": s(align),
                                   "verticalAlignment": s("middle"), "leftMargin": i(8 if align == "left" else 0)},
                    "selector": {"id": state}}

        def fill(state, col):
            return {"properties": {"fillColor": color(col), "transparency": n(0)}, "selector": {"id": state}}
        objects = {
            "icon": [{"properties": {"shapeType": s("blank")}, "selector": {"id": "default"}},
                     {"properties": {"show": b(False)}}],
            "text": [{"properties": {"show": b(True)}}, txt("default", fg, font), txt("hover", NAVY, "Segoe UI Semibold"),
                     txt("press", NAVY, "Segoe UI Semibold")],
            "fill": [{"properties": {"show": b(True)}}, fill("default", base), fill("hover", hover), fill("press", press)],
            "outline": [{"properties": {"show": b(False)}}],
            "shape": [{"properties": {"tileShape": s("rectangleRounded"), "rectangleRoundedCurve": i(8)}}],
        }
        link = {"show": b(True), "type": s("Back" if back else "PageNavigation")}
        if page:
            link["navigationSection"] = s(page)
        if tooltip:
            link["tooltip"] = s(tooltip)
            link["showDefaultTooltip"] = b(False)
        cobj = container(bg=False, header=False, pad=(0, 0, 0, 0))
        cobj["visualLink"] = [{"properties": link}]
        self.add("actionButton", x, y, w, h, objects=objects, cobj=cobj)

    # componentes ----------------------------------------------------------------------------
    def text(self, x, y, w, h, paragraphs):
        """paragraphs: list of list of (text, size_pt, color, font, url?)"""
        paras = []
        for runs in paragraphs:
            tr = []
            for r in runs:
                txt, size, col, font = r[:4]
                run = {"value": txt, "textStyle": {"fontSize": f"{size}pt", "color": col, "fontFamily": font}}
                if len(r) > 4 and r[4]:
                    run["url"] = r[4]
                tr.append(run)
            paras.append({"textRuns": tr})
        self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paras}}]},
                 cobj=container(bg=False, pad=(0, 0, 0, 0)))

    def header(self, title, subtitle, tiles=True):
        self.text(MX, 16, 640, 36, [[(title, 20, NAVY, "Segoe UI")]])
        self.text(MX, 50, 640 if tiles else MW, 38, [[(subtitle, 9, TXT, "Segoe UI")]])
        if tiles:
            self.priority_buttons(MR - 420, 16, 420, 50)

    def card(self, x, y, w, h, measure, label=None, size=22, col=INK, bg=True, align="left", colmeasure=None,
             font="Segoe UI Semibold", pad=(8, 26, 10, 6), label_col=STEEL, fill=CARD):
        objects = {
            "value": [{"properties": {
                "fontSize": n(size), "fontFamily": s(font), "horizontalAlignment": s(align), "bold": b(False),
                "labelDisplayUnits": n(1),
                "fontColor": mcolor(colmeasure) if colmeasure else color(col)}, "selector": {"id": "default"}}],
            "label": [{"properties": {
                "show": b(bool(label)), "position": s("aboveValue"), "fontSize": n(9.5), "fontColor": color(label_col),
                "fontFamily": s("Segoe UI"), "horizontalAlignment": s(align)}, "selector": {"id": "default"}}],
            "layout": [{"properties": {"alignment": s(align), "backgroundShow": b(False), "paddingUniform": i(0)},
                        "selector": {"id": "default"}}],
            # a forma interna do card usa o 'background' branco do tema: pinta com a cor de quem está atrás
            "fillCustom": [{"properties": {"show": b(True), "fillColor": color(fill), "transparency": n(0)},
                            "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": b(False)}, "selector": {"id": "default"}}],
            "accentBar": [{"properties": {"show": b(False)}, "selector": {"id": "default"}}],
            "padding": [{"properties": {"paddingSelection": s("Narrow")}, "selector": {"id": "default"}}],
        }
        self.add("cardVisual", x, y, w, h, query={"Data": {"projections": [proj(MF(measure), label or measure)]}},
                 objects=objects, cobj=container(bg=bg, pad=pad if bg else (0, 0, 0, 0), header=False))

    def kpi(self, x, y, w, h, measure, label, sub=None, subcolor=None, valcolor=None, size=22):
        """KPI: valor (com cor de status quando há meta) + linha de apoio (ícone + status + meta)."""
        self.card(x, y, w, h, measure, label, size=size, colmeasure=valcolor)
        if sub:
            self.card(x + 14, y + h - 28, w - 24, 20, sub, None, size=9, col=TXT, bg=False, colmeasure=subcolor,
                      font="Segoe UI")

    def kpi_row(self, y, h, items, size=22):
        k = len(items)
        w = (MW - GAP * (k - 1)) / k
        for idx, it in enumerate(items):
            it = dict(it)
            self.kpi(MX + idx * (w + GAP), y, w, h, size=size, **it)

    def slicer(self, x, y, w, h, t, c, title, mode="Dropdown"):
        objects = {
            "data": [{"properties": {"mode": s(mode)}}],
            "header": [{"properties": {"show": b(True), "text": s(title), "fontColor": color(STEEL), "textSize": n(9),
                                       "fontFamily": s("Segoe UI")}}],
            "items": [{"properties": {"fontColor": color(NAVY), "textSize": n(9), "fontFamily": s("Segoe UI"),
                                      "background": color(WHITE)}}],
            "selection": [{"properties": {"singleSelect": b(False), "selectAllCheckboxEnabled": b(True)}}],
        }
        self.add("slicer", x, y, w, h, query={"Values": {"projections": [proj(CF(t, c), active=True)]}},
                 objects=objects, cobj=container(bg=False, pad=(2, 2, 4, 4), header=False))

    def priority_buttons(self, x, y, w, h):
        """Segmentação em botões (estilo da referência): branco → hover creme → selecionado amarelo."""
        def st(state, props):
            return {"properties": props, "selector": {"id": state}}
        objects = {
            "layout": [{"properties": {"rowCount": i(1), "columnCount": i(4)}}],
            "value": [st("default", {"fontColor": color(NAVY), "fontSize": n(9), "fontFamily": s("Segoe UI"),
                                     "horizontalAlignment": s("center")}),
                      st("interaction:hover", {"fontColor": color(NAVY), "fontFamily": s("Segoe UI Semibold")}),
                      st("selection:selected", {"fontColor": color(NAVY), "fontFamily": s("Segoe UI Semibold")})],
            "fillCustom": [{"properties": {"show": b(True)}},
                           st("default", {"fillColor": color(WHITE), "transparency": n(0)}),
                           st("interaction:hover", {"fillColor": color(HOVER), "transparency": n(0)}),
                           st("interaction:press", {"fillColor": color(PRESS), "transparency": n(0)}),
                           st("selection:selected", {"fillColor": color(YELLOW), "transparency": n(0)})],
            "outline": [{"properties": {"show": b(True)}}, st("default", {"lineColor": color(NAVY), "weight": n(1)})],
            "shapeCustomRectangle": [st("default", {"tileShape": s("rectangleRounded"), "rectangleRoundedCurve": i(8)})],
            "accentBar": [{"properties": {"show": b(False)}}],
            "label": [{"properties": {"show": b(False)}}],
            "padding": [st("default", {"paddingSelection": s("Custom"), "paddingUniform": i(2)})],
            "selection": [{"properties": {"strictSingleSelect": b(False), "selectAllCheckboxEnabled": b(False)}}],
        }
        self.add("advancedSlicerVisual", x, y, w, h,
                 query={"Values": {"projections": [proj(CF("dim_priority", "prioridade_nome"), active=True)]}},
                 objects=objects, cobj=container(bg=False, pad=(0, 0, 0, 0), header=False))

    def tiles(self, x, y, w, h, t, c):
        """Segmentação em blocos horizontais (estilo da referência), sem cabeçalho."""
        objects = {
            "data": [{"properties": {"mode": s("Basic")}}],
            "general": [{"properties": {"orientation": i(1), "outlineColor": color(NAVY), "outlineWeight": n(0)}}],
            "header": [{"properties": {"show": b(False)}}],
            "items": [{"properties": {"fontColor": color(NAVY), "background": color(WHITE), "textSize": n(9),
                                      "fontFamily": s("Segoe UI"), "outlineColor": color(NAVY),
                                      "outlineStyle": n(7)}}],
            "selection": [{"properties": {"singleSelect": b(False), "selectAllCheckboxEnabled": b(False)}}],
        }
        self.add("slicer", x, y, w, h, query={"Values": {"projections": [proj(CF(t, c), active=True)]}},
                 objects=objects, cobj=container(bg=False, pad=(0, 0, 0, 0), header=False))

    def axes(self, pct=False, value_show=True, gridlines=True):
        va = {"show": b(value_show), "showAxisTitle": b(False), "labelColor": color(TXT), "fontSize": n(9),
              "gridlineShow": b(gridlines), "gridlineColor": color(GRID), "gridlineStyle": s("dotted"),
              "gridlineThickness": n(1), "start": n(0)}
        if pct:
            va["end"] = n(1)
        return {
            "categoryAxis": [{"properties": {"show": b(True), "labelColor": color(TXT), "fontSize": n(9),
                                             "showAxisTitle": b(False), "axisLineColor": color(AXIS),
                                             "maxMarginFactor": n(40), "gridlineShow": b(False)}}],
            "valueAxis": [{"properties": va}],
        }

    def bar(self, x, y, w, h, title, cat, measure, label, kind="clusteredBarChart", sort_by_cat=True, labels=True,
            filters=None, tooltips=(), colormeasure=None, axis=None, avg_line=False):
        objects = self.axes(value_show=not labels if axis is None else axis, gridlines=not labels if axis is None else axis)
        objects["legend"] = [{"properties": {"show": b(False)}}]
        objects["dataPoint"] = [{"properties": {"fill": color(S1)}}]
        if colormeasure:  # cor por status (regra no DAX), com rótulo de dados sempre visível
            objects["dataPoint"].append({"properties": {"fill": mcolor(colormeasure)},
                                         "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}})
        objects["labels"] = [{"properties": {"show": b(labels), "color": color(INK), "fontSize": n(9),
                                             "labelPosition": s("OutsideEnd"), "enableBackground": b(False),
                                             "labelDisplayUnits": n(1)}}]
        if avg_line:  # linha média (painel Análise), tracejada em cinza, com rótulo do valor
            objects["averageLine"] = [{"properties": {
                "show": b(True), "displayName": s("Média"), "lineColor": color(META), "transparency": n(0),
                "style": s("dashed"), "position": s("front"), "dataLabelShow": b(True),
                "dataLabelColor": color(TXT), "dataLabelText": s("NameAndValue"),
                "dataLabelHorizontalPosition": s("right"), "dataLabelVerticalPosition": s("above"),
                "dataLabelDisplayUnits": n(1)}, "selector": {"metadata": f"_Medidas.{measure}"}}]
        q = {"Category": {"projections": [proj(cat, active=True)]},
             "Y": {"projections": [proj(MF(measure), label)]}}
        if tooltips:
            q["Tooltips"] = {"projections": [proj(MF(t), lab) for t, lab in tooltips]}
        sort = [{"field": cat, "direction": "Ascending"}] if sort_by_cat else \
            [{"field": MF(measure), "direction": "Descending"}]
        self.add(kind, x, y, w, h, query=q, objects=objects, cobj=container(title), sort=sort, filters=filters)

    def columns_avg(self, x, y, w, h, title, cat, measure, label, avg_measure, avg_label, colormeasure,
                    filters=None, tooltips=()):
        """Colunas com cor condicional + linha da média (tracejada, cinza) no mesmo eixo: sem eixo duplo."""
        objects = self.axes(value_show=False, gridlines=False)
        objects["valueAxis"][0]["properties"]["secShow"] = b(False)  # linha usa a escala das colunas
        objects["legend"] = [{"properties": {"show": b(True), "position": s("TopRight"), "labelColor": color(TXT),
                                             "fontSize": n(9)}}]
        objects["dataPoint"] = [
            {"properties": {"fill": color(S1)}},
            {"properties": {"fill": mcolor(colormeasure)},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}},
            {"properties": {"fill": color(META)}, "selector": {"metadata": f"_Medidas.{avg_measure}"}}]
        objects["lineStyles"] = [{"properties": {"strokeWidth": n(2), "showMarker": b(False), "lineStyle": s("dashed")}}]
        objects["labels"] = [{"properties": {"show": b(True), "color": color(INK), "fontSize": n(8),
                                             "labelPosition": s("OutsideEnd"), "labelDisplayUnits": n(1)}},
                             {"properties": {"show": b(False)}, "selector": {"metadata": f"_Medidas.{avg_measure}"}}]
        q = {"Category": {"projections": [proj(cat, active=True)]},
             "Y": {"projections": [proj(MF(measure), label)]},
             "Y2": {"projections": [proj(MF(avg_measure), avg_label)]}}
        if tooltips:
            q["Tooltips"] = {"projections": [proj(MF(t), lab) for t, lab in tooltips]}
        self.add("lineClusteredColumnComboChart", x, y, w, h, query=q, objects=objects, cobj=container(title),
                 sort=[{"field": cat, "direction": "Ascending"}], filters=filters)

    def line(self, x, y, w, h, title, cat, series, pct=False, filters=None, tooltips=(), markers=False,
             labels=False, label_density=None):
        """series: list of (measure, label, color, dashed)"""
        objects = self.axes(pct=pct)
        objects["legend"] = [{"properties": {"show": b(len(series) > 1), "position": s("TopRight"),
                                             "labelColor": color(TXT), "fontSize": n(9)}}]
        objects["dataPoint"] = [{"properties": {"fill": color(c)}, "selector": {"metadata": f"_Medidas.{m}"}}
                                for m, _, c, _ in series]
        objects["lineStyles"] = [{"properties": {"strokeWidth": n(2), "showMarker": b(markers),
                                                 "markerSize": n(4)}}] + [
            {"properties": {"lineStyle": s("dashed" if d else "solid"), "showMarker": b(markers and not d)},
             "selector": {"metadata": f"_Medidas.{m}"}} for m, _, _, d in series]
        lab_props = {"show": b(labels), "color": color(INK), "fontSize": n(8), "labelPosition": s("Above"),
                     "enableBackground": b(True), "backgroundColor": color(CARD), "backgroundTransparency": n(20),
                     "labelDisplayUnits": n(1)}
        if label_density is not None:
            lab_props["labelDensity"] = s(f"{label_density}%")
        objects["labels"] = [{"properties": lab_props}] + [
            {"properties": {"show": b(False)}, "selector": {"metadata": f"_Medidas.{m}"}}
            for m, _, _, d in series if d]  # a meta (tracejada) não leva rótulo
        q = {"Category": {"projections": [proj(cat, active=True)]},
             "Y": {"projections": [proj(MF(m), lab) for m, lab, _, _ in series]}}
        if tooltips:
            q["Tooltips"] = {"projections": [proj(MF(t), lab) for t, lab in tooltips]}
        self.add("lineChart", x, y, w, h, query=q, objects=objects, cobj=container(title),
                 sort=[{"field": cat, "direction": "Ascending"}], filters=filters)

    def grid_objects(self):
        return {
            "grid": [{"properties": {"gridHorizontal": b(True), "gridHorizontalColor": color(WHITE),
                                     "gridHorizontalWeight": n(2), "gridVertical": b(False), "rowPadding": n(3),
                                     "outlineColor": color(GRID)}}],
            "columnHeaders": [{"properties": {"fontColor": color(NAVY), "backColor": color(CARD),
                                              "fontFamily": s("Segoe UI Semibold"), "fontSize": n(9),
                                              "wordWrap": b(True), "autoSizeColumnWidth": b(True)}}],
            "values": [{"properties": {"fontColorPrimary": color(INK), "backColorPrimary": color(CARD),
                                       "fontColorSecondary": color(INK), "backColorSecondary": color(CARD),
                                       "fontSize": n(9), "fontFamily": s("Segoe UI")}}],
        }

    def table(self, x, y, w, h, title, fields, sort, filters=None, cond=(), bars=()):
        objects = self.grid_objects()
        objects["values"] += list(cond)
        if bars:
            objects["columnFormatting"] = list(bars)
        objects["total"] = [{"properties": {"totals": b(False)}}]
        self.add("tableEx", x, y, w, h, query={"Values": {"projections": fields}}, objects=objects,
                 cobj=container(title), sort=sort, filters=filters)

    def save(self):
        d = DEF / "pages" / self.name
        page = {"$schema": PSCHEMA, "name": self.name, "displayName": self.display, "displayOption": "FitToPage",
                "height": round(H * SCALE), "width": round(W * SCALE)}
        page.update(self.extra)
        wj(d / "page.json", page)
        for v in self.visuals:
            wj(d / "visuals" / v["name"] / "visual.json", v)


def wj(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


# Campos comuns ------------------------------------------------------------------------------------
DATE, WEEK = CF("dim_date", "date"), CF("dim_date", "week_start")
PRIO = CF("dim_priority", "prioridade")
GROUP, ANALYST = CF("dim_group", "group_name"), CF("dim_analyst", "analyst_name")
FAIXA = CF("fact_incident", "faixa_reatribuicao")
ESPERA = CF("fact_incident", "passou_por_espera")
ARTIGO = CF("fact_incident", "uso_base_conhecimento")
NAV_STD = [("dim_date", "month_year_label", "Mês de abertura"), ("dim_group", "group_name", "Grupo final")]
half = (MW - GAP) / 2
TOP, KPI_H = 88, 92
R2 = TOP + KPI_H + GAP           # 192
ROW_H = (H - 16 - R2 - GAP) / 2  # 250
R3 = R2 + ROW_H + GAP

pages = []

# 0. Capa ---------------------------------------------------------------------------------------------
p = Page("capa", "Capa")
p.image(0, 0, W, H, COVER_IMG)  # fundo: degradê, pontos, arcos, faixa de cores, sparkline e sombra do painel
p.text(80, 104, 560, 24, [[("PORTFÓLIO DE BI  ·  PROJETO 1 DE 5", 10, SKY, "Segoe UI Semibold")]])
p.text(80, 130, 600, 150, [[("Operação de", 38, WHITE, "Segoe UI Semibold")],
                           [("Service Desk", 38, WHITE, "Segoe UI Semibold")]])
p.text(80, 278, 560, 40, [[("Onde o SLA quebra, e por quê?", 22, YELLOW, "Segoe UI")]])
p.text(80, 326, 540, 70, [[("Log real e anonimizado de uma instância ServiceNow: 141.712 atualizações de 24.918 "
                            "incidentes. Python + DuckDB → modelo estrela → Power BI, com 53 testes de qualidade "
                            "e formatação condicional para decisão.", 11, ICE, "Segoe UI")]])
p.button(80, 408, 250, 48, "Entrar no relatório  →", page="visao_executiva", size=13, base=YELLOW, fg=NAVY,
         font="Segoe UI Semibold", hover=WHITE, press=CREAM)
p.text(80, 474, 560, 24, [[("Visão executiva  ·  SLA por grupo  ·  Fluxo  ·  Ping-pong  ·  Conhecimento  ·  Sobre",
                            9, SKY, "Segoe UI")]])
p.signature(80, 614, 36, 12, WHITE, 300)
# painel branco com os números do período
PX, PY, PW, PH = 712, 96, 488, 500
p.add("textbox", PX, PY, PW, PH,
      objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
      cobj=container(fill=WHITE, radius=18, header=False, pad=(0, 0, 0, 0)))
p.text(PX + 24, PY + 20, PW - 48, 28, [[("O período em números", 13, NAVY, "Segoe UI Semibold")]])
cw, ch = (PW - 48 - GAP) / 2, 132
for idx, it in enumerate([
        dict(measure="Incidentes", label="Incidentes", sub="Subtítulo Incidentes"),
        dict(measure="SLA %", label="SLA cumprido", sub="Subtítulo SLA", subcolor="Cor Status SLA",
             valcolor="Cor Status SLA"),
        dict(measure="MTTR Mediana (h)", label="MTTR mediano (h)", sub="Subtítulo MTTR", subcolor="Cor Texto MTTR",
             valcolor="Cor Texto MTTR"),
        dict(measure="Reatribuição Média", label="Reatribuição média", sub="Subtítulo Reatribuição",
             subcolor="Cor Texto Reatribuição", valcolor="Cor Texto Reatribuição")]):
    r_, c_ = divmod(idx, 2)
    p.kpi(PX + 24 + c_ * (cw + GAP), PY + 64 + r_ * (ch + GAP), cw, ch, size=28, **it)
p.text(PX + 24, PY + 64 + 2 * (ch + GAP) + 8, PW - 48, 120, [
    [("Leitura rápida", 10, NAVY, "Segoe UI Semibold")],
    [("• Reatribuição é o principal fator de quebra: 0 trocas = 78% de SLA; 4 ou mais = 19%.", 9, INK, "Segoe UI")],
    [("• Incidentes críticos e altos quase nunca cumprem o SLA (1,9% e 0,5%).", 9, INK, "Segoe UI")],
    [("• A espera ocupa 39% do tempo de atendimento.", 9, INK, "Segoe UI")],
    [("Metas de SLA, MTTR e reatribuição são premissas (página Sobre).", 8, TXT, "Segoe UI")]])
p.text(PX, PY + PH + 12, PW, 20, [[("Fonte: UCI Machine Learning Repository, dataset 498 (CC BY 4.0)", 8, SKY,
                                    "Segoe UI")]])
pages.append(p)

# 1. Visão executiva --------------------------------------------------------------------------------
p = Page("visao_executiva", "Visão executiva")
p.frame(NAV_STD)
p.header("Visão executiva",
         "Incidentes ServiceNow (log real, anonimizado). Cores = status contra a meta: verde na meta, âmbar atenção, "
         "vermelho crítico. Tendências nas 13 semanas completas (29/02 a 29/05/2016).")
p.kpi_row(TOP, KPI_H, [
    dict(measure="Incidentes", label="Incidentes", sub="Subtítulo Incidentes"),
    dict(measure="SLA %", label="SLA cumprido", sub="Subtítulo SLA", subcolor="Cor Status SLA",
         valcolor="Cor Status SLA"),
    dict(measure="MTTR Mediana (h)", label="MTTR mediano (h)", sub="Subtítulo MTTR", subcolor="Cor Texto MTTR",
         valcolor="Cor Texto MTTR"),
    dict(measure="Backlog Médio Diário", label="Backlog médio/dia", sub="Subtítulo Backlog"),
    dict(measure="Taxa de Reabertura %", label="Taxa de reabertura", sub="Subtítulo Reabertura",
         subcolor="Cor Texto Reabertura", valcolor="Cor Texto Reabertura"),
    dict(measure="Reatribuição Média", label="Reatribuição média", sub="Subtítulo Reatribuição",
         subcolor="Cor Texto Reatribuição", valcolor="Cor Texto Reatribuição"),
])
p.line(MX, R2, half, ROW_H, "SLA % por semana de abertura vs. meta", WEEK,
       [("SLA %", "SLA %", S1, False), ("Meta SLA %", "Meta", META, True)], pct=True, filters=MAIN_PERIOD,
       markers=True, labels=True, tooltips=[("Incidentes", "Incidentes"), ("Incidentes Fora do SLA", "Fora do SLA")])
p.columns_avg(MX + half + GAP, R2, half, ROW_H, "Incidentes abertos por semana (âmbar = acima da média)", WEEK,
      "Incidentes", "Incidentes", "Média Semanal de Incidentes", "Média semanal", "Cor Coluna vs Média",
      filters=MAIN_PERIOD,
      tooltips=[("SLA %", "SLA %"), ("MTTR Mediana (h)", "MTTR mediano (h)")])
p.line(MX, R3, half, ROW_H, "Backlog no fim do dia", DATE, [("Backlog na Data", "Backlog", S1, False)],
       filters=MAIN_PERIOD, labels=True, tooltips=[("Aging Médio do Backlog (dias)", "Aging médio (dias)")])
q = (half - GAP) / 2
p.bar(MX + half + GAP, R3, q, ROW_H, "SLA % por prioridade", PRIO, "SLA %", "SLA %", colormeasure="Cor Barra SLA",
      tooltips=[("Incidentes", "Incidentes"), ("MTTR Mediana (h)", "MTTR mediano (h)")])
p.bar(MX + half + 2 * GAP + q, R3, q, ROW_H, "SLA % por nº de reatribuições", FAIXA, "SLA %", "SLA %",
      colormeasure="Cor Barra SLA", tooltips=[("Incidentes", "Incidentes"), ("MTTR Mediana (h)", "MTTR mediano (h)")])
pages.append(p)

# 2. SLA por grupo ------------------------------------------------------------------------------------
p = Page("sla_por_grupo", "SLA por grupo")
p.frame([("dim_date", "month_year_label", "Mês de abertura"), ("dim_channel", "canal", "Canal")])
p.header("SLA por grupo e prioridade",
         "Fundo da célula = status do SLA (verde ≥ 80%, âmbar até 15 p.p. abaixo, vermelho mais que isso). "
         "Expanda (+) um grupo para ver os analistas. À direita, onde atacar primeiro.")
mw = 600
mobj = p.grid_objects()
mobj["values"].append({"properties": {"backColor": mcolor("Cor Fundo SLA")},
                       "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": "_Medidas.SLA %"}})
mobj["rowHeaders"] = [{"properties": {"fontColor": color(INK), "fontFamily": s("Segoe UI"), "fontSize": n(9)}}]
mobj["subTotals"] = [{"properties": {"rowSubtotals": b(True), "columnSubtotals": b(True)}}]
p.add("pivotTable", MX, TOP, mw, H - 16 - TOP,
      query={"Rows": {"projections": [proj(GROUP, "Grupo", True), proj(ANALYST, "Analista")]},
             "Columns": {"projections": [proj(PRIO, "Prioridade", True)]},
             "Values": {"projections": [proj(MF("Incidentes"), "Inc."), proj(MF("SLA %"), "SLA %")]}},
      sort=[{"field": MF("Incidentes"), "direction": "Descending"}],
      objects=mobj, cobj=container("Matriz grupo × prioridade (ordenada por volume)"))
p.table(MX + mw + GAP, TOP, MW - mw - GAP, H - 16 - TOP, "Onde o SLA quebra em volume (prioridade de ação)",
        [proj(GROUP, "Grupo"), proj(MF("Incidentes Fora do SLA"), "Fora do SLA"), proj(MF("SLA %"), "SLA %"),
         proj(MF("MTTR Mediana (h)"), "MTTR med. (h)"), proj(MF("Reatribuição Média"), "Reatrib. média")],
        sort=[{"field": MF("Incidentes Fora do SLA"), "direction": "Descending"}],
        bars=[data_bar(MF("Incidentes Fora do SLA"))],
        cond=[cf_back(MF("SLA %"), "Cor Fundo SLA"), cf_back(MF("MTTR Mediana (h)"), "Cor Fundo MTTR"),
              cf_font(MF("Reatribuição Média"), "Cor Texto Reatribuição")])
pages.append(p)

# 3. Fluxo do incidente ---------------------------------------------------------------------------------
p = Page("fluxo_incidente", "Fluxo do incidente")
p.frame(NAV_STD)
p.header("Fluxo do incidente: onde o chamado espera",
         "Âmbar = estados de espera (Aguardando…). 'Resolvido' e 'Fechado' ficam de fora: são a espera pelo "
         "fechamento automático (~5 dias), não atendimento.")
p.kpi_row(TOP, KPI_H, [
    dict(measure="% Passou por Espera", label="Incidentes que passaram por espera"),
    dict(measure="% do Tempo em Espera", label="Tempo de atendimento em espera"),
    dict(measure="Horas Medianas por Passagem", label="Mediana por passagem de estado (h)"),
])
p.bar(MX, R2, half, H - 16 - R2, "Horas médias por incidente em cada estado (antes da resolução)",
      CF("dim_state", "estado"), "Horas Médias por Incidente no Estado", "Horas médias", colormeasure="Cor Barra Estado",
      filters=[cat_filter("dim_state", "fase", ["'Aberto'", "'Em espera'"])],
      tooltips=[("Incidentes no Estado", "Incidentes no estado"), ("Horas Medianas por Passagem", "Mediana por passagem (h)")])
p.bar(MX + half + GAP, R2, half, ROW_H, "SLA % com e sem espera", ESPERA, "SLA %", "SLA %",
      colormeasure="Cor Barra SLA", tooltips=[("Incidentes", "Incidentes")])
p.bar(MX + half + GAP, R3, half, ROW_H, "MTTR mediano (h) com e sem espera (meta ≤ 24 h)", ESPERA,
      "MTTR Mediana (h)", "MTTR mediano (h)", colormeasure="Cor Barra MTTR", tooltips=[("Incidentes", "Incidentes")])
pages.append(p)

# 4. Ping-pong ----------------------------------------------------------------------------------------------
p = Page("ping_pong", "Ping-pong")
p.frame(NAV_STD)
p.header("Ping-pong entre grupos: reatribuição e seu custo",
         "Troca = grupo diferente entre atualizações consecutivas. Fundo = status de SLA e MTTR do par. "
         "Botão direito num incidente → Detalhar abre a linha do tempo.")
p.kpi_row(TOP, KPI_H, [
    dict(measure="Trocas de Grupo", label="Trocas de grupo"),
    dict(measure="% com Reatribuição", label="Incidentes com reatribuição"),
    dict(measure="Reatribuição Média", label="Reatribuições por incidente", sub="Subtítulo Reatribuição",
         subcolor="Cor Texto Reatribuição", valcolor="Cor Texto Reatribuição"),
])
INC_N = CF("fact_incident", "incident_number")
REATR = CF("fact_incident", "reassignment_count")
STATUS = CF("fact_incident", "status_sla")
p.table(MX, R2, half, ROW_H, "Pares de grupos com mais trocas",
        [proj(CF("dim_group_origem", "grupo_origem"), "Origem"), proj(CF("dim_group_destino", "grupo_destino"), "Destino"),
         proj(MF("Trocas de Grupo"), "Trocas"), proj(MF("SLA % dos Incidentes com Troca"), "SLA %"),
         proj(MF("MTTR Mediana dos Incidentes com Troca (h)"), "MTTR med. (h)")],
        sort=[{"field": MF("Trocas de Grupo"), "direction": "Descending"}],
        bars=[data_bar(MF("Trocas de Grupo"))],
        cond=[cf_back(MF("SLA % dos Incidentes com Troca"), "Cor Fundo SLA Troca"),
              cf_back(MF("MTTR Mediana dos Incidentes com Troca (h)"), "Cor Fundo MTTR Troca")])
p.table(MX, R3, half, ROW_H, "Incidentes com mais reatribuições",
        [proj(INC_N, "Incidente"), proj(PRIO, "Prioridade"), proj(GROUP, "Grupo final"), proj(REATR, "Reatrib."),
         proj(CF("fact_incident", "resolution_hours"), "Horas até resolver"), proj(STATUS, "SLA")],
        sort=[{"field": REATR, "direction": "Descending"}],
        bars=[data_bar(REATR)], cond=[cf_font(STATUS, "Cor Texto SLA Incidente")])
p.bar(MX + half + GAP, R2, half, ROW_H, "SLA % por nº de reatribuições", FAIXA, "SLA %", "SLA %",
      colormeasure="Cor Barra SLA", tooltips=[("Incidentes", "Incidentes")])
p.bar(MX + half + GAP, R3, half, ROW_H, "MTTR mediano (h) por nº de reatribuições (meta ≤ 24 h)", FAIXA,
      "MTTR Mediana (h)", "MTTR mediano (h)", colormeasure="Cor Barra MTTR", tooltips=[("Incidentes", "Incidentes")])
pages.append(p)

# 5. Base de conhecimento --------------------------------------------------------------------------------------
p = Page("base_conhecimento", "Base de conhecimento")
p.frame(NAV_STD)
p.header("Base de conhecimento: uso e efeito",
         "Correlação não é causa: o artigo tende a ser usado nos casos mais difíceis. Compare dentro da mesma "
         "categoria (fundo = status do SLA) antes de concluir.")
p.kpi_row(TOP, KPI_H, [
    dict(measure="% com Base de Conhecimento", label="Incidentes com artigo"),
    dict(measure="SLA % com Artigo", label="SLA com artigo"),
    dict(measure="SLA % sem Artigo", label="SLA sem artigo"),
    dict(measure="MTTR Mediana com Artigo (h)", label="MTTR med. c/ artigo (h)"),
    dict(measure="MTTR Mediana sem Artigo (h)", label="MTTR med. s/ artigo (h)"),
])
third = (MW - GAP) / 3
p.bar(MX, R2, third, ROW_H, "SLA % com e sem artigo", ARTIGO, "SLA %", "SLA %", colormeasure="Cor Barra SLA",
      tooltips=[("Incidentes", "Incidentes")])
p.bar(MX, R3, third, ROW_H, "MTTR mediano (h) com e sem artigo", ARTIGO, "MTTR Mediana (h)", "MTTR mediano (h)",
      colormeasure="Cor Barra MTTR", tooltips=[("Incidentes", "Incidentes")])
p.table(MX + third + GAP, R2, MW - third - GAP, H - 16 - R2,
        "Por categoria: onde o artigo está e o que muda (ordenado por volume)",
        [proj(CF("dim_category", "category"), "Categoria"), proj(MF("Incidentes"), "Incidentes"),
         proj(MF("% com Base de Conhecimento"), "% com artigo"), proj(MF("SLA % com Artigo"), "SLA com artigo"),
         proj(MF("SLA % sem Artigo"), "SLA sem artigo"), proj(MF("MTTR Mediana com Artigo (h)"), "MTTR med. com (h)"),
         proj(MF("MTTR Mediana sem Artigo (h)"), "MTTR med. sem (h)")],
        sort=[{"field": MF("Incidentes"), "direction": "Descending"}],
        bars=[data_bar(MF("Incidentes"))],
        cond=[cf_back(MF("SLA % com Artigo"), "Cor Fundo SLA com Artigo"),
              cf_back(MF("SLA % sem Artigo"), "Cor Fundo SLA sem Artigo")])
pages.append(p)

# 6. Detalhe do incidente (drill-through, oculta na navegação) ----------------------------------------------------
dt_filter = cat_filter("fact_incident", "incident_number", ["'INC0019396'"], how="Drillthrough")
p = Page("detalhe_incidente", "Detalhe do incidente", extra={
    "pageBinding": {"name": uid("binding", "detalhe"), "type": "Drillthrough", "referenceScope": "Default"},
    "filterConfig": {"filters": [dt_filter]},
    "visibility": "HiddenInViewMode",
})
p.frame(back=True)
p.card(MX, 16, 560, 44, "Título do Incidente", None, size=20, col=NAVY, bg=False, font="Segoe UI", fill=WHITE)
p.text(MX, 56, MW, 28, [[("Drill-through: na página Ping-pong, botão direito num incidente → Detalhar → Detalhe do "
                           "incidente. Fundo âmbar = 24 h ou mais sem atualização; vermelho = 72 h ou mais.",
                           9, TXT, "Segoe UI")]])
p.kpi_row(TOP, KPI_H, [
    dict(measure="Prioridade do Incidente", label="Prioridade"),
    dict(measure="Grupo Final do Incidente", label="Grupo final"),
    dict(measure="Status SLA do Incidente", label="Resultado do SLA", valcolor="Cor Texto SLA Incidente"),
    dict(measure="MTTR (h)", label="Horas até resolver", valcolor="Cor Texto MTTR"),
    dict(measure="Reatribuições", label="Reatribuições", valcolor="Cor Texto Reatribuição"),
    dict(measure="Trocas de Grupo", label="Trocas de grupo"),
], size=15)
E = "fact_incident_event"
DUR = CF(E, "duration_hours")
p.table(MX, R2, MW, H - 16 - R2, "Linha do tempo de eventos",
        [proj(CF(E, "event_seq"), "#"), proj(CF(E, "updated_at"), "Atualizado em"), proj(CF("dim_state", "estado"), "Estado"),
         proj(CF("dim_state", "fase"), "Fase"), proj(CF(E, "event_group_name"), "Grupo"),
         proj(CF(E, "event_analyst_name"), "Analista"), proj(DUR, "Horas até o próximo evento")],
        sort=[{"field": CF(E, "event_seq"), "direction": "Ascending"}],
        cond=[cf_back(DUR, "Cor Fundo Duração Evento")])
pages.append(p)

# 7. Sobre ---------------------------------------------------------------------------------------------------------
p = Page("sobre", "Sobre")
p.frame()
p.header("Sobre este relatório", "Fonte, método, metas, atualização e limitações", tiles=False)
col_w = (MW - 24) / 2
H1, BODY = ("Segoe UI Semibold", 12, NAVY), ("Segoe UI", 10, INK)


def para(t, style=BODY, url=None):
    return [(t, style[1], style[2], style[0], url)]


p.add("textbox", MX, TOP, col_w, H - 16 - TOP, cobj=container(pad=(16, 16, 18, 18), header=False), objects={
    "general": [{"properties": {"paragraphs": [{"textRuns": [{"value": r[0], "textStyle": {
        "fontSize": f"{r[1]}pt", "color": r[2], "fontFamily": r[3]}, **({"url": r[4]} if r[4] else {})}
        for r in prg]} for prg in [
        para("Pergunta de negócio", H1),
        para("Onde o SLA do Service Desk quebra, e por quê? Público: gestores das áreas de atendimento."),
        para(""),
        para("Fonte", H1),
        para("Incident management process enriched event log, UCI Machine Learning Repository, dataset 498 "
             "(Amaral, Fantinato e Peres, 2018; DOI 10.24432/C57S4H; licença CC BY 4.0). Log de auditoria real, "
             "anonimizado, de uma instância ServiceNow: 141.712 atualizações de 24.918 incidentes."),
        para("https://archive.ics.uci.edu/dataset/498", BODY, "https://archive.ics.uci.edu/dataset/498"),
        para(""),
        para("Método", H1),
        para("ETL em Python + DuckDB (SQL versionado) gera um modelo estrela em Parquet. 53 regras de qualidade "
             "bloqueiam o pipeline se algo falhar. Layout e formatação deste relatório também são gerados por código."),
        para(""),
        para("Atualização", H1),
        para("Dataset estático (histórico). Para atualizar: python etl/01_servicenow.py e Atualizar no Power BI."),
        para(""),
        para("Código, documentação e testes", H1),
        para("github.com/ferreiraiwill/portfolio-bi-01-service-desk", BODY, GITHUB),
    ]]}}]})
p.add("textbox", MX + col_w + 24, TOP, col_w, H - 16 - TOP, cobj=container(pad=(16, 16, 18, 18), header=False), objects={
    "general": [{"properties": {"paragraphs": [{"textRuns": [{"value": r[0], "textStyle": {
        "fontSize": f"{r[1]}pt", "color": r[2], "fontFamily": r[3]}, **({"url": r[4]} if r[4] else {})}
        for r in prg]} for prg in [
        para("Como ler as cores", H1),
        para("Azul-marinho = valor medido. Cinza tracejado = meta. Verde = na meta; âmbar = atenção; "
             "vermelho = crítico. O status vem sempre com número, ícone (✔ ▲ ✖) ou rótulo, nunca só pela cor."),
        para(""),
        para("Metas de referência (premissas ajustáveis)", H1),
        para("O dataset não traz as metas contratuais. Valores adotados (pasta 9. Metas no modelo):"),
        para("• SLA ≥ 80%. Atenção até 15 p.p. abaixo; crítico abaixo disso."),
        para("• MTTR mediano ≤ 24 h. Atenção até 48 h; crítico acima."),
        para("• Reabertura ≤ 2%. Atenção até 3%; crítico acima."),
        para("• Reatribuição média ≤ 0,8. Atenção até 1,0; crítico acima."),
        para("• Linha do tempo: 24 h ou mais sem atualização = atenção; 72 h ou mais = crítico."),
        para(""),
        para("Limitações do dado", H1),
        para("• 98% dos incidentes foram abertos entre 29/02 e 31/05/2016; as tendências usam as 13 semanas completas."),
        para("• Todos os incidentes estão fechados: o backlog é histórico (aberto no fim de cada dia)."),
        para("• 1.556 incidentes fechados não têm data de resolução: ficam fora do MTTR."),
        para("• O dataset traz só o resultado do SLA (made_sla), sem a meta em horas nem as pausas do relógio."),
        para("• Grupos, analistas, categorias e locais são códigos anonimizados."),
    ]]}}]})
pages.append(p)


# Tema e metadados ----------------------------------------------------------------------------------------------------
THEME = {
    "name": "Portfolio BI Navy",
    "dataColors": [NAVY, STEEL, SKY, YELLOW, "#8C6BB1", "#E39B5B", "#5AA9A0", "#C0504D"],
    "foreground": INK, "foregroundNeutralSecondary": TXT, "foregroundNeutralTertiary": META,
    "background": WHITE, "backgroundLight": CARD, "backgroundNeutral": GRID, "tableAccent": NAVY,
    "good": "#0AAC23", "neutral": "#FBB315", "bad": "#DC3C3D",
    "maximum": NAVY, "center": ICE, "minimum": WHITE,
    "textClasses": {
        "callout": {"fontSize": 22 * SCALE, "fontFace": "Segoe UI Semibold", "color": INK},
        "title": {"fontSize": 11 * SCALE, "fontFace": "Segoe UI", "color": STEEL},
        "header": {"fontSize": 10 * SCALE, "fontFace": "Segoe UI Semibold", "color": NAVY},
        "label": {"fontSize": 9 * SCALE, "fontFace": "Segoe UI", "color": TXT},
    },
    "visualStyles": {
        "page": {"*": {
            "background": [{"color": {"solid": {"color": NAVY}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": NAVY}}, "transparency": 0}],
        }},
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": CARD}}, "radius": 14 * SCALE}],
            "dropShadow": [{"show": False}],
            "title": [{"fontColor": {"solid": {"color": STEEL}}, "fontSize": 11 * SCALE, "fontFamily": "Segoe UI"}],
        }},
        "slicer": {"*": {
            "selection": [{"selectedColor": {"solid": {"color": YELLOW}}}],
        }},
    },
}


def main():
    base_theme = BASE_THEME.read_bytes()  # preservado antes de recriar a pasta
    if RP.exists():
        shutil.rmtree(RP)
    wj(PBIP / "ServiceDesk.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": "ServiceDesk.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    wj(RP / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": "../ServiceDesk.SemanticModel"}}})
    wj(RP / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "ServiceDesk"},
        "config": {"version": "2.0", "logicalId": "8d3b6c1e-3f0a-4c2e-9b71-5a4e2d1f0c93"}})
    wj(DEF / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    rv = {"visual": "2.4.0", "report": "3.0.0", "page": "2.3.0"}
    wj(DEF / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY25SU11", "reportVersionAtImport": rv, "type": "SharedResources"},
            "customTheme": {"name": "PortfolioBI.json", "reportVersionAtImport": rv, "type": "RegisteredResources"}},
        "objects": {"outspacePane": [{"properties": {"expanded": b(False), "visible": b(True)}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY25SU11", "path": "BaseThemes/CY25SU11.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "PortfolioBI.json", "path": "PortfolioBI.json", "type": "CustomTheme"},
                       {"name": LINKEDIN_IMG, "path": LINKEDIN_IMG, "type": "Image"},
                       {"name": COVER_IMG, "path": COVER_IMG, "type": "Image"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    BASE_THEME.parent.mkdir(parents=True, exist_ok=True)
    BASE_THEME.write_bytes(base_theme)
    wj(RP / "StaticResources" / "RegisteredResources" / "PortfolioBI.json", THEME)
    (RP / "StaticResources" / "RegisteredResources" / LINKEDIN_IMG).write_text(LINKEDIN_SVG, encoding="utf-8")
    (RP / "StaticResources" / "RegisteredResources" / COVER_IMG).write_text(COVER_SVG, encoding="utf-8")
    wj(DEF / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [pg.name for pg in pages], "activePageName": pages[0].name})
    for pg in pages:
        pg.save()
    print(f"[ok] relatório: {len(pages)} páginas, {sum(len(pg.visuals) for pg in pages)} visuais")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
