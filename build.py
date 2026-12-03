#!/usr/bin/env python3
"""Bouwt de statische HTML-pagina's van modernpeople.one uit de Markdown-bronnen.

Geen externe pakketten nodig: uitsluitend de standaard Python-bibliotheek.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent
SOURCE_REPO = SITE_DIR.parent / "modern-people"
UPDATED = "3 december 2026"

NAV_ITEMS = [
    ("/", "Start"),
    ("/tien-minuten", "10 minuten"),
    ("/manifest", "Manifest"),
    ("/plan", "Plan"),
    ("/tafel", "Tafel"),
    ("/piet", "Piet"),
    ("/aantekeningen", "Aantekeningen"),
]

OLD_PROJECTS_BLOCK = """### Alle zes levende projecten als springplank in één tandem
- **Modern People (`modernpeople.one`):** het overkoepelende bos boven de grond en het sobere open thuis voor het Manifest, dit plan en de startmap voor vrije tafels.
- **Substrate:** de stille, open economische bodem.
- **Bombos:** zit al midden in echte Nederlandse MKB-bedrijven (mail, boekhouding, workflows) en draagt via zijn eigen DNA het Sport-1 en Sport-2 werkbank- en overdrachtsdenken rechtstreeks de praktijk in.
- **Poldermarketing (inclusief PolderAI):** loopt binnen bij groeiende bedrijven als AI-native partner en helpt hen stap voor stap over van lawaaierige oude marketing naar agent-leesbare waarheid, Benoemde Stilte en Open Boeken.
- **PietxBaudoinxAI en Picturing Museums:** de artistieke, filosofische en museale dragers van Modern People die het culturele netwerk openen waar echte vriendschap en langdurig vertrouwen ontstaan."""

NEW_PROJECTS_BLOCK = """### Zes levende sporen naast elkaar (elk op eigen benen)
- **Modern People (`modernpeople.one`):** het overkoepelende bos boven de grond en het sobere open thuis voor het Manifest, dit plan en de startmap voor vrije tafels.
- **Substrate:** de stille, open economische bodem onder MIT-licentie.
- **Bombos:** een zelfstandig bedrijf (samen met Lou, Maurice en Maxim) dat werkt aan AI-werkers met beslissingsgeheugen voor Nederlandse MKB-bedrijven. Bombos is geen instrument van Substrate; wat er op de werkvloer geleerd wordt over echte bedrijfsvoering houdt de voeten in de klei.
- **Poldermarketing (inclusief PolderAI):** Piets eenmanszaak voor bedrijven die willen overstappen van lawaaierige oude marketing naar eerlijke feitenbladen, nee-lijsten, heldere offerte-afspraken en agent-leesbare waarheid.
- **PietxBaudoinxAI en Picturing Museums:** zelfstandig artistiek en museaal werk rond beeldhouwkunst en AI (onder meer rond het werk van Joris Baudoin). Kunst is van zichzelf en nooit een verkoopkanaal of middel voor iets anders."""


def sync_sources() -> None:
    """Kopieert MANIFEST.md en PLAN.md uit de bronrepo als die lokaal aanwezig is."""
    manifest_src = SOURCE_REPO / "MANIFEST.md"
    if manifest_src.exists():
        (SITE_DIR / "manifest.md").write_text(
            manifest_src.read_text(encoding="utf-8"), encoding="utf-8"
        )

    plan_src = SOURCE_REPO / "PLAN.md"
    if plan_src.exists():
        text = plan_src.read_text(encoding="utf-8")
        text = text.replace("[MANIFEST.md](MANIFEST.md)", "[MANIFEST.md](/manifest)")
        text = re.sub(
            r"\[(Substrate|substrate)\]\([^)]*repos/substrate\)",
            r"[\1](https://github.com/pietbaudoinsarvi-pixel/substrate)",
            text,
        )
        if OLD_PROJECTS_BLOCK in text:
            text = text.replace(OLD_PROJECTS_BLOCK, NEW_PROJECTS_BLOCK)
        (SITE_DIR / "plan.md").write_text(text, encoding="utf-8")


def slugify(text: str, seen: dict[str, int]) -> str:
    plain = re.sub(r"[`*_~]", "", text)
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", plain)
    slug = plain.lower()
    replacements = {
        "ë": "e",
        "é": "e",
        "è": "e",
        "ê": "e",
        "ï": "i",
        "í": "i",
        "ö": "o",
        "ó": "o",
        "ü": "u",
        "ú": "u",
        "ä": "a",
        "á": "a",
        "à": "a",
        "ç": "c",
    }
    for src, dst in replacements.items():
        slug = slug.replace(src, dst)
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-") or "sectie"
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count + 1}"


def render_inline(raw: str) -> str:
    """Rendert inline Markdown veilig naar HTML."""
    tokens: list[str] = []

    def stash(html_fragment: str) -> str:
        idx = len(tokens)
        tokens.append(html_fragment)
        return f"\x00TOK{idx}\x00"

    # 1. Inline code eerst beschermen
    def repl_code(match: re.Match[str]) -> str:
        return stash(f"<code>{html.escape(match.group(1))}</code>")

    text = re.sub(r"`([^`]+)`", repl_code, raw)

    # 2. Markdown-links beschermen
    def repl_link(match: re.Match[str]) -> str:
        label = render_inline_formatting(html.escape(match.group(1)))
        url = match.group(2).strip()
        safe_url = html.escape(url, quote=True)
        return stash(f'<a href="{safe_url}">{label}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    # 3. Overige tekst escapen en bold/italic/e-mail renderen
    text = html.escape(text)
    text = render_inline_formatting(text)
    text = re.sub(
        r"\b([A-Za-z0-9._%+-]+@modernpeople\.one)\b",
        r'<a href="mailto:\1">\1</a>',
        text,
    )

    # 4. Gestashte tokens terugzetten
    for idx, fragment in enumerate(tokens):
        text = text.replace(f"\x00TOK{idx}\x00", fragment)

    return text


def render_inline_formatting(escaped: str) -> str:
    text = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", escaped)
    text = re.sub(
        r"(?<![A-Za-z0-9*])\*([^*\n]+?)\*(?![A-Za-z0-9*])",
        r"<em>\1</em>",
        text,
    )
    return text


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = split_table_row(stripped)
    return bool(cells) and all(bool(re.fullmatch(r":?-{3,}:?", c)) for c in cells)


def is_block_start(lines: list[str], i: int) -> bool:
    line = lines[i]
    s = line.strip()
    if not s:
        return True
    if s.startswith("```"):
        return True
    if re.match(r"^#{1,4}\s+", s):
        return True
    if re.fullmatch(r"(-{3,}|\*{3,})", s):
        return True
    if s.startswith(">"):
        return True
    if re.match(r"^[-*]\s+", s):
        return True
    if re.match(r"^\d+\.\s+", s):
        return True
    if "|" in s and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
        return True
    return False


def markdown_to_html(md_text: str) -> tuple[str, list[tuple[int, str, str]], str]:
    """Zet Markdown om naar (html, toc_items, first_h1)."""
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    seen_slugs: dict[str, int] = {}
    first_h1 = ""
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        # Fenced code block
        if s.startswith("```"):
            lang = s[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            cls = f' class="lang-{html.escape(lang, quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if re.fullmatch(r"(-{3,}|\*{3,})", s):
            out.append("<hr>")
            i += 1
            continue

        # Heading
        m_head = re.match(r"^(#{1,4})\s+(.+)$", s)
        if m_head:
            level = len(m_head.group(1))
            raw_title = m_head.group(2).strip()
            slug = slugify(raw_title, seen_slugs)
            rendered = render_inline(raw_title)
            if level == 1 and not first_h1:
                first_h1 = re.sub(r"[`*_]", "", raw_title)
            else:
                if level in (1, 2):
                    toc.append((level, slug, re.sub(r"[`*_]", "", raw_title)))
            out.append(f'<h{level} id="{slug}">{rendered}</h{level}>')
            i += 1
            continue

        # Table
        if "|" in s and i + 1 < n and is_table_separator(lines[i + 1]):
            headers = split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1
            thead = "".join(f"<th>{render_inline(h)}</th>" for h in headers)
            body_rows = []
            for row in rows:
                padded = row + [""] * max(0, len(headers) - len(row))
                tds = "".join(f"<td>{render_inline(c)}</td>" for c in padded[: len(headers)])
                body_rows.append(f"<tr>{tds}</tr>")
            out.append(
                '<div class="table-wrap"><table>'
                f"<thead><tr>{thead}</tr></thead>"
                f"<tbody>{''.join(body_rows)}</tbody>"
                "</table></div>"
            )
            continue

        # Blockquote
        if s.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            inner_html, _, _ = markdown_to_html("\n".join(q_lines))
            out.append(f"<blockquote>{inner_html}</blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", s):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item_lines = [re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()]
                i += 1
                while (
                    i < n
                    and lines[i].startswith("  ")
                    and not re.match(r"^\s*[-*]\s+", lines[i])
                    and not re.match(r"^\s*\d+\.\s+", lines[i])
                    and lines[i].strip()
                ):
                    item_lines.append(lines[i].strip())
                    i += 1
                items.append(f"<li>{render_inline(' '.join(item_lines))}</li>")
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", s):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_lines = [re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()]
                i += 1
                while (
                    i < n
                    and lines[i].startswith("  ")
                    and not re.match(r"^\s*\d+\.\s+", lines[i])
                    and not re.match(r"^\s*[-*]\s+", lines[i])
                    and lines[i].strip()
                ):
                    item_lines.append(lines[i].strip())
                    i += 1
                items.append(f"<li>{render_inline(' '.join(item_lines))}</li>")
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        # Paragraph
        para_lines = [s]
        i += 1
        while i < n and not is_block_start(lines, i):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out), toc, first_h1


def render_nav(current_path: str) -> str:
    links = []
    for href, label in NAV_ITEMS:
        if href == "/":
            continue
        aria = ' aria-current="page"' if href == current_path else ""
        links.append(f'<a href="{href}"{aria}>{html.escape(label)}</a>')
    brand_aria = ' aria-current="page"' if current_path == "/" else ""
    return (
        '<header class="site-nav">'
        f'<a class="brand" href="/"{brand_aria}>Modern People</a>'
        + "".join(links)
        + "</header>"
    )


def render_toc(toc: list[tuple[int, str, str]]) -> str:
    if not toc:
        return ""
    items = []
    for level, slug, title in toc:
        prefix = "<strong>" if level == 1 else ""
        suffix = "</strong>" if level == 1 else ""
        items.append(f'<li><a href="#{slug}">{prefix}{html.escape(title)}{suffix}</a></li>')
    return (
        '<details class="toc no-print">'
        "<summary>Inhoudsopgave</summary>"
        f"<ul>{''.join(items)}</ul>"
        "</details>"
    )


def render_shell(
    *,
    title: str,
    description: str,
    current_path: str,
    body_html: str,
    raw_md: str | None = None,
    open_box: str | None = None,
    hide_open_box_in_print: bool = False,
) -> str:
    canonical = f"https://modernpeople.one{'' if current_path == '/' else current_path}"
    raw_part = (
        f' · <a href="{html.escape(raw_md)}">Ruwe Markdown</a>' if raw_md else ""
    )
    open_cls = "open-box no-print" if hide_open_box_in_print else "open-box"
    open_section = (
        f'<aside class="{open_cls}"><h2>Wat hier nog niet klopt</h2><p>{open_box}</p></aside>'
        if open_box
        else ""
    )
    return f"""<!doctype html>
<html lang="nl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <link rel="canonical" href="{html.escape(canonical, quote=True)}">
  <link rel="stylesheet" href="/styles.css">
</head>
<body>
  {render_nav(current_path)}
  <main>
    {body_html}
    {open_section}
  </main>
  <footer class="site-foot">
    <p>
      Modern People · Bijgewerkt op {UPDATED} · Alles onder MIT-licentie (vrij te kopiëren en forken){raw_part} ·
      <a href="/llms.txt">llms.txt</a> ·
      <a href="https://github.com/pietbaudoinsarvi-pixel/modernpeople-site">GitHub</a> ·
      <a href="mailto:piet@modernpeople.one">piet@modernpeople.one</a>
    </p>
  </footer>
</body>
</html>
"""


def build_index() -> None:
    body = """<h1>Modern People</h1>
<p class="home-lead">Een open plan en een paar gewoontes voor mensen die meer tijd, meer vakmanschap en minder papier willen.</p>
<p>Deze plek kent geen trackers, geen cookies, geen nieuwsbrieffuik en geen lidmaatschap. Alles wat hier staat is platte tekst onder MIT-licentie, voor mens en machine dezelfde woorden. Kopieer het, verander het of zet je eigen naam erboven.</p>
<ul class="home-links">
  <li>
    <a href="/tien-minuten">Het Manifest in tien minuten</a>
    <span>De kern op één rustig leesscherm, zonder jargon: Bram de hovenier, de vijf sporen en de Openheidsladder.</span>
  </li>
  <li>
    <a href="/manifest">Het Grote Manifest van Modern People</a>
    <span>De volledige tekst over het leven boven de grond, spel, vakmanschap, kunst, vrije tafels en de mens-AI-ontmoeting.</span>
  </li>
  <li>
    <a href="/plan">Het Grote Omvormingsplan (Modern People en Substrate)</a>
    <span>Hoe bewustzijn, open bedrijven, lokale AI nu en open robotica later in tandem bewegen richting minder wrijving en meer echte tijd.</span>
  </li>
  <li>
    <a href="/tafel">Een vrije tafel openen (één A4)</a>
    <span>Een uitprintbaar blad zonder logo om in je eigen keuken, werkplaats of schuur te beginnen.</span>
  </li>
  <li>
    <a href="/piet">Piet Baudoin: Waarde, Stilte en Gat</a>
    <span>Wie hier schrijft, waar hij van leeft, wat hij wel en niet deelt en wat er nog eerlijk ontbreekt.</span>
  </li>
  <li>
    <a href="/aantekeningen">Aantekeningen over mensen (de Kaartproef)</a>
    <span>Welke beroepsaantekeningen Piet lokaal bewaart, het Mensenslot en hoe je met één woord alles laat wissen.</span>
  </li>
</ul>
<p>De stille economische bodem in Rust staat open op <a href="https://github.com/pietbaudoinsarvi-pixel/substrate">github.com/pietbaudoinsarvi-pixel/substrate</a>. Vragen, tegenspraak of zin in een echt gesprek: schrijf naar <a href="mailto:piet@modernpeople.one">piet@modernpeople.one</a>.</p>"""
    html_doc = render_shell(
        title="Modern People",
        description="Een open plan en een paar gewoontes voor mensen die meer tijd, meer vakmanschap en minder papier willen.",
        current_path="/",
        body_html=body,
        open_box=(
            "Deze site staat pas net live en de eerste vijf open bedrijven en eerste vrije tafels zonder mij moeten "
            "zich in de praktijk nog bewijzen. Zie je een fout, een holle zin of iets dat schuurt? Mail "
            '<a href="mailto:piet@modernpeople.one">piet@modernpeople.one</a> of open een pull request op GitHub.'
        ),
    )
    (SITE_DIR / "index.html").write_text(html_doc, encoding="utf-8")


def build_markdown_page(
    *,
    md_name: str,
    html_name: str,
    current_path: str,
    page_title: str,
    description: str,
    open_box: str,
    with_toc: bool = False,
    print_banner: str | None = None,
    hide_open_box_in_print: bool = False,
) -> None:
    md_path = SITE_DIR / md_name
    raw = md_path.read_text(encoding="utf-8")
    content_html, toc, _ = markdown_to_html(raw)

    meta_parts = [f"Bijgewerkt op {UPDATED}", f'<a href="/{md_name}">Lees als ruwe Markdown</a>']
    if print_banner:
        meta_parts.append(print_banner)
    meta_html = f'<p class="meta no-print">{" · ".join(meta_parts)}</p>'

    if with_toc:
        toc_html = render_toc(toc)
        # Zet meta en inhoudsopgave direct onder de eerste <h1>
        content_html = re.sub(
            r"(</h1>)",
            rf"\1\n{meta_html}\n{toc_html}",
            content_html,
            count=1,
        )
    else:
        content_html = re.sub(
            r"(</h1>)",
            rf"\1\n{meta_html}",
            content_html,
            count=1,
        )

    html_doc = render_shell(
        title=f"{page_title} · Modern People",
        description=description,
        current_path=current_path,
        body_html=content_html,
        raw_md=f"/{md_name}",
        open_box=open_box,
        hide_open_box_in_print=hide_open_box_in_print,
    )
    (SITE_DIR / html_name).write_text(html_doc, encoding="utf-8")


def build_404() -> None:
    body = """<h1>Deze pagina staat hier niet</h1>
<p>Het adres dat je opvroeg bestaat niet of is verplaatst. Ga terug naar het <a href="/">startscherm van Modern People</a> of bekijk de <a href="/tien-minuten">leesversie van tien minuten</a>.</p>"""
    html_doc = render_shell(
        title="Pagina niet gevonden · Modern People",
        description="Deze pagina bestaat niet op modernpeople.one.",
        current_path="/404",
        body_html=body,
    )
    (SITE_DIR / "404.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    sync_sources()
    build_index()

    build_markdown_page(
        md_name="tien-minuten.md",
        html_name="tien-minuten.html",
        current_path="/tien-minuten",
        page_title="Het Manifest in tien minuten",
        description="De leesversie van Modern People in tien minuten: Bram de hovenier, vijf sporen en de Openheidsladder.",
        open_box=(
            "Een samenvatting slaat altijd nuance over. Wie de hele argumentatie, de tegenstemmen en de zachte kanten wil "
            'toetsen, leest beter het volledige <a href="/manifest">Manifest</a> en het <a href="/plan">Plan</a>.'
        ),
    )
    build_markdown_page(
        md_name="manifest.md",
        html_name="manifest.html",
        current_path="/manifest",
        page_title="Het Grote Manifest van Modern People",
        description="Het volledige, open en forkbare Manifest van Modern People.",
        with_toc=True,
        open_box=(
            "Dit Manifest is een levende tekst, geen dogma. Waar de praktijk van vakmensen, families of buurten laat zien "
            "dat een alinea niet klopt of te groot spreekt, wordt hij bijgewerkt op GitHub."
        ),
    )
    build_markdown_page(
        md_name="plan.md",
        html_name="plan.html",
        current_path="/plan",
        page_title="Het Grote Omvormingsplan",
        description="Hoe Modern People en Substrate in tandem bewegen: van eerste open bedrijven tot open werkplaatsen en robotica.",
        with_toc=True,
        open_box=(
            "Veel mijlpalen in dit plan staan nog voor de deur (de eerste vijf open bedrijven, de eerste publieke "
            "anker-inkoper, de eerste tafels buiten mij om). Zodra een proef slaagt of faalt, komt de echte uitkomst op deze site."
        ),
    )
    build_markdown_page(
        md_name="tafel.md",
        html_name="tafel.html",
        current_path="/tafel",
        page_title="Een vrije tafel openen",
        description="Eén uitprintbaar A4 zonder logo om zelf een vrije tafel te openen.",
        print_banner="Druk op Ctrl+P of Cmd+P om schoon op één A4 te printen",
        hide_open_box_in_print=True,
        open_box=(
            "Dit blad is pas getest aan de eerste keukentafels. Wat op een andere plek beter werkt, mag je direct "
            "veranderen op je eigen afdruk."
        ),
    )
    build_markdown_page(
        md_name="piet.md",
        html_name="piet.html",
        current_path="/piet",
        page_title="Piet Baudoin: Waarde, Stilte en Gat",
        description="De open kaart van Piet Baudoin volgens de Openheidsladder: Waarde, Stilte en Gat.",
        open_box=(
            "De lijst onder Gat is geen bescheidenheid maar de echte stand van zaken op 3 december 2026. "
            "De heropeningsdatum voor het eerste Open Jaarboek staat op 2 december 2027."
        ),
    )
    build_markdown_page(
        md_name="aantekeningen.md",
        html_name="aantekeningen.html",
        current_path="/aantekeningen",
        page_title="Aantekeningen over mensen (de Kaartproef)",
        description="Transparantie en AVG-rechten voor de lokale beroepsportretten van Piet Baudoin.",
        open_box=(
            "Vind je dat een regel hier strenger, korter of duidelijker moet, of wil je direct je kaart inzien of laten "
            'wissen? Schrijf rechtstreeks naar <a href="mailto:piet@modernpeople.one">piet@modernpeople.one</a>.'
        ),
    )
    build_404()
    print("modernpeople.one gebouwd: 7 pagina's + 404.html")


if __name__ == "__main__":
    main()
