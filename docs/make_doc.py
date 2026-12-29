"""Build the Romanian Word report. Numbers are read from results/*.csv.
uv run --with python-docx python docs/make_doc.py
"""
import csv
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
BLUE = RGBColor(0x1F, 0x4E, 0x8C)


def ro(x, n=0):
    return f"{x:.{n}f}".replace(".", ",")


# ---- data
rep = [r for r in csv.DictReader(open(ROOT / "results/article_replication.csv", encoding="utf-8"))
       if r["obstacles"] == "rectangles" and r["cut_corners"] == "False"]
nodes = {p: np.mean([float(r["nodes"]) for r in rep if r["planner"] == p]) for p in {r["planner"] for r in rep}}
runs = list(csv.DictReader(open(ROOT / "results/webots_runs.csv", encoding="utf-8")))
normal = [r for r in runs if r["surprise"] == "False"]
box = [r for r in runs if r["surprise"] == "True"]
A, G = "A* (Euclidean)", "Grover, block markers"
mean = lambda key, p: np.mean([float(r[key]) for r in normal if r["planner"] == p])
assert all(r["reached"] == "True" and r["collisions"] == "0" for r in runs)
clear = min(float(r["min_clearance_cm"]) for r in runs)

# ---- document set-up
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.top_margin = sec.bottom_margin = Cm(2.2)


def font(style, size, bold=None, color=None, before=0, after=6, keep=False):
    s = doc.styles[style]
    s.font.name, s.font.size, s.font.bold = "Calibri", Pt(size), bold
    fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + a), None)
    fonts.set(qn("w:eastAsia"), "Calibri")
    if color is not None:
        s.font.color.rgb = color
    s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(after)
    s.paragraph_format.keep_with_next = keep


font("Normal", 11, after=7)
doc.styles["Normal"].paragraph_format.line_spacing = 1.12
lang = OxmlElement("w:lang")
lang.set(qn("w:val"), "ro-RO")
doc.styles["Normal"].element.get_or_add_rPr().append(lang)
font("Title", 25, True, BLUE, 0, 4)
font("Subtitle", 13, False, RGBColor(0x55, 0x5B, 0x66), 0, 14)
font("Heading 1", 16, True, BLUE, 18, 6, True)
font("Heading 2", 12.5, True, RGBColor(0x33, 0x33, 0x33), 10, 4, True)
font("Caption", 9.5, False, RGBColor(0x55, 0x5B, 0x66), 3, 12)
font("List Bullet", 11, after=4)
font("List Number", 11, after=4)


def para(text, style=None):
    """**bold** is the only markup."""
    p = doc.add_paragraph(style=style)
    for i, part in enumerate(text.split("**")):
        p.add_run(part).bold = True if i % 2 else None
    return p


def bullets(*items, style="List Bullet"):
    for t in items:
        para(t, style)


def formula(text):
    p = doc.add_paragraph()
    m = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    p._p.append(parse_xml(f'<m:oMathPara xmlns:m="{m}"><m:oMath><m:r><m:t xml:space="preserve">{text}</m:t></m:r></m:oMath></m:oMathPara>'))


count = {"Figura": 0, "Tabelul": 0}


def caption(kind, text, keep=False):
    count[kind] += 1
    p = doc.add_paragraph(f"{kind} {count[kind]}. {text}", style="Caption")
    p.paragraph_format.keep_with_next = keep


def picture(source, width, text, alt):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(0)
    shape = p.add_run().add_picture(source if isinstance(source, io.BytesIO) else str(ROOT / source), width=Cm(width))
    shape._inline.docPr.set("descr", alt)
    caption("Figura", text)


def table(text, header, rows, widths, strong=()):
    caption("Tabelul", text, True)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    for i, row in enumerate([header] + rows):
        tr = t.rows[i]._tr.get_or_add_trPr()
        tr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            tr.append(OxmlElement("w:tblHeader"))
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Cm(widths[j])
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = i < len(rows)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(value)
            run.font.size, run.bold = Pt(10), i == 0 or i - 1 in strong
            if i == 0:
                run.font.color.rgb = RGBColor(255, 255, 255)
            fill = "1F4E8C" if i == 0 else "E6EEF8" if i - 1 in strong else None
            if fill:
                shd = OxmlElement("w:shd")
                for k, v in (("val", "clear"), ("color", "auto"), ("fill", fill)):
                    shd.set(qn("w:" + k), v)
                cell._tc.get_or_add_tcPr().append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def chart():
    labels = ["Dijkstra", "A* euclidian", "Grover"]
    here = [nodes["Dijkstra"], nodes[A], nodes[G]]
    there = [585.1, 295.6, 214.3]
    plt.rcParams.update({"font.size": 11, "font.family": "Calibri", "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    for shift, v, c, l in ((-0.2, there, "#B4BAC4", "Raportat în articol"), (0.2, here, "#1F4E8C", "Reimplementarea noastră")):
        ax.bar_label(ax.bar(np.arange(3) + shift, v, 0.38, color=c, label=l), fmt="%.0f", padding=3)
    ax.set_xticks(range(3), labels)
    ax.set_ylabel("Celule vizitate, în medie")
    ax.margins(y=0.12)
    ax.legend(frameon=False, loc="upper center")
    out = io.BytesIO()
    fig.savefig(out, dpi=200)
    out.seek(0)
    return out


# footer with the page number
p = sec.footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
    r = p.add_run()
    e = OxmlElement("w:fldChar" if kind else "w:instrText")
    if kind:
        e.set(qn("w:fldCharType"), kind)
    else:
        e.text = text
    r._r.append(e)

# ---- text
doc.core_properties.title = "Căutare ghidată de algoritmul Grover pentru un robot mobil"
doc.core_properties.author = ""
doc.core_properties.language = "ro-RO"
doc.add_paragraph("Căutare ghidată de algoritmul Grover pentru un robot mobil", style="Title")
doc.add_paragraph("Reimplementare, model 3D și simulare. Problema P033, decembrie 2026", style="Subtitle")

doc.add_heading("Rezumat", 1)
para("Un articol recent propune ca planificarea drumului unui robot să fie ghidată de probabilități calculate cu algoritmul cuantic Grover, simulat pe un calculator obișnuit. Am reimplementat metoda după ecuațiile publicate și am comparat-o cu algoritmii clasici.")
para(f"**Nu am putut reproduce avantajul raportat.** Pe 300 de hărți, metoda vizitează în medie {ro(nodes[G])} de celule, aproape la fel ca Dijkstra ({ro(nodes['Dijkstra'])}) și de aproape trei ori mai multe decât A* ({ro(nodes[A])}). Articolul raportează 214.")
para("Am modelat apoi un robot mobil în MitCad și l-am simulat în Webots pe aceleași hărți. Robotul a ajuns la țintă în toate cele 12 rulări, fără coliziuni, inclusiv când pe traseu a apărut un obstacol necunoscut.")

doc.add_heading("1. Problema", 1)
para("Un robot mobil primește o hartă împărțită în celule libere și ocupate și trebuie să găsească un drum scurt până la țintă. Algoritmii clasici diferă prin numărul de celule pe care le verifică:")
bullets("**Dijkstra** caută în toate direcțiile și găsește drumul cel mai scurt.",
        "**A*** folosește distanța estimată până la țintă, deci verifică mai puține celule. Dacă estimarea nu depășește distanța reală, găsește tot drumul cel mai scurt.")
para("Întrebarea proiectului: ghidarea de tip Grover reduce și mai mult căutarea, față de A*?")

doc.add_heading("2. Metoda din articol", 1)
para("Algoritmul Grover pornește cu probabilități egale pentru toate celulele. La fiecare iterație crește probabilitatea celulelor marcate. Pentru N celule, dintre care M marcate, numărul de iterații este:")
formula("r = ⌊(π/4) · √(N/M)⌋")
para("Pentru un bloc de 10 × 10 celule cu un singur marcaj rezultă r = 7. Probabilitatea P intră apoi în costul fiecărui pas, unde w este lungimea pasului (1 sau √2), iar γ = 1:")
formula("Cost(n) = cost(curent) + w(curent, n) + γ · (1 − P(n))")
doc.add_heading("De ce ghidarea are efect mic", 2)
para("Simularea produce doar **două valori** ale probabilității: una pentru celulele marcate și una pentru toate celelalte. Cu un singur marcaj, aproape toți pașii primesc aceeași penalizare. Nu apare un „culoar” spre țintă, iar căutarea se comportă aproape ca Dijkstra.")
para("Articolul nu precizează cum se aleg marcajele. Am încercat trei variante: doar ținta, un marcaj în fiecare bloc de 10 × 10 de pe traseul direct și, ca limită ideală, întregul drum corect cunoscut dinainte.")

doc.add_heading("3. Experimentul", 1)
para("Condițiile urmează articolul: hărți de 30 × 30, obstacole dreptunghiulare pe circa 15% din suprafață, deplasare în 8 direcții, din colț în colț. Am folosit 300 de hărți, față de 30 în articol.")
rows = [["Dijkstra", ro(nodes["Dijkstra"]), "585"], ["A* euclidian", ro(nodes[A]), "296"], ["A* octil", ro(nodes["A* (octile)"]), "netestat"],
        ["Grover, un marcaj la țintă", ro(nodes["Grover, goal marker"]), "neprecizat"], ["Grover, un marcaj pe bloc", ro(nodes[G]), "214"],
        ["Grover, drum cunoscut dinainte", ro(nodes["Grover, path known in advance"]), "netestat"]]
table("Celule vizitate, în medie. Articolul nu spune ce marcaje a folosit pentru valoarea 214.", ["Metodă", "La noi", "În articol"], rows, [7.5, 3.5, 3.5], strong=(4,))
picture(chart(), 13.5, "Celule vizitate: valorile din articol și cele obținute de noi.", "Grafic cu bare: Dijkstra, A* și Grover, în articol și la noi")
bullets("Concluzia rămâne aceeași pentru obstacole dreptunghiulare sau împrăștiate, cu sau fără trecere pe la colțuri.",
        "Între 1 și 14 iterații, pe 100 de hărți, numărul mediu de celule variază doar între 752 și 755. Articolul arată un minim clar la 7.",
        f"Nici cu drumul corect cunoscut dinainte ({ro(nodes['Grover, path known in advance'])} de celule) metoda nu ajunge la A*.")

doc.add_heading("4. Modelul 3D", 1)
para("Robotul este modelat parametric în MitCad: dimensiunile sunt parametri, iar modelul se reface automat când se schimbă unul. Simularea citește aceiași parametri, deci robotul simulat are dimensiunile celui desenat.")
picture("cad/export/views.png", 16.2, "Robotul asamblat (stânga) și interiorul cu capacul ascuns (dreapta): bateria și un motor. Randări MitCad.", "Robot cilindric albastru cu două roți și lidar, apoi același robot fără capac")
table("Dimensiuni principale.", ["Element", "Valoare"], [["Gabarit (diametru × înălțime)", "160 × 112 mm"], ["Roți (diametru × lățime)", "65 × 14 mm"], ["Distanța dintre roți", "124 mm"],
      ["Bile de sprijin", "2 × Ø18 mm"], ["Lidar (diametru × înălțime)", "70 × 34 mm"]], [8, 5])
para("Verificarea din MitCad nu găsește nicio suprapunere între cele 11 piese. Placa de bază, compartimentul, capacul și roata sunt exportate și ca STL, pentru imprimare 3D.")
para("**Este un prototip digital.** Lipsesc șuruburile, prinderea motoarelor, cablajul și placa electronică. Motoarele, bateria și lidarul sunt volume simplificate, nu modele comerciale.")

doc.add_heading("5. Simularea în Webots", 1)
para("Am folosit primele cinci hărți din experiment, fără să le alegem după rezultat. O celulă are 25 cm, deci camera are 7,5 × 7,5 m. Pe fiecare hartă, robotul a condus o dată cu A* și o dată cu Grover.")
picture("results/media/comparison.png", 16.2, "Aceeași hartă: A* (stânga) și Grover (dreapta). Albastru: celule verificate. Portocaliu: drumul ales. Verde: start. Roșu: țintă.", "Două vederi ale simulării; în dreapta aproape toată podeaua este albastră")
rows = []
for i in range(5):
    a, g = (next(r for r in normal if r["map"] == str(i) and r["planner"] == p) for p in (A, G))
    rows.append([str(i + 1), a["nodes"], g["nodes"], ro(float(a["path_m"]), 2), ro(float(g["path_m"]), 2), ro(float(a["drive_s"])), ro(float(g["drive_s"]))])
rows.append(["Medie", ro(mean("nodes", A)), ro(mean("nodes", G)), ro(mean("path_m", A), 2), ro(mean("path_m", G), 2), ro(mean("drive_s", A)), ro(mean("drive_s", G))])
table("Rezultatele din simulare.", ["Harta", "Celule A*", "Celule Grover", "Drum A* (m)", "Drum Grover (m)", "Timp A* (s)", "Timp Grover (s)"], rows, [1.8, 2.2, 2.5, 2.4, 2.8, 2.2, 2.5], strong=(5,))
para("Ambele metode găsesc drumuri la fel de lungi. Timpii de mers diferă puțin, după numărul de viraje, nu pentru că una dintre metode ar conduce mai repede.")
doc.add_heading("Obstacol necunoscut", 2)
para("În alte două rulări, pe traseu a apărut o cutie care nu era pe hartă. Lidarul a detectat-o, iar robotul a replanificat o singură dată și a ocolit-o.")
picture("results/media/surprise.png", 16.2, "Cutia roșie apare pe traseu, robotul se apropie, apoi o ocolește. Punctele portocalii arată drumul inițial.", "Trei cadre succesive cu robotul care ocolește o cutie roșie")
para(f"Replanificarea a verificat {box[0]['replan_nodes']} de celule cu A* și {box[1]['replan_nodes']} cu Grover. Distanța minimă față de obstacole, în toate cele 12 rulări, a fost de {ro(clear, 1)} cm.")
para("Ca test de control, am repetat rularea ignorând lidarul. Robotul a atins cutia, iar programul a înregistrat 4 contacte. Detectarea coliziunilor funcționează, deci rezultatul „zero coliziuni” este credibil.")

doc.add_heading("6. Observații despre surse", 1)
bullets("**Raportul P033 descrie altă formulă.** Raportul adaugă −log P la euristică. Articolul adaugă 1 − P la costul fiecărui pas. Am testat separat și formula din raport: nici ea nu întrece A*.",
        "**Lungimea drumului.** În Fig. 2 din articol, traseul merge de la (0, 0) la (29, 29), deci are cel puțin 29·√2 ≈ 41,01. Tabelul 1 dă pentru Dijkstra media 40,82. Este posibil ca tabelul să folosească alte puncte de start și de sosire.",
        "**Fig. 3 din articol** arată circa 950 de celule vizitate la 14 iterații, pe o hartă cu 900 de celule.",
        "**Hărțile noastre nu sunt identice cu ale autorului.** Diferă și rezultatele algoritmilor clasici, mai ales A* cu distanța Manhattan.")
para("Aceste observații **nu dovedesc că articolul este greșit**. Codul autorului poate face ceva ce textul nu descrie. Articolul oferă datele la cerere, iar pasul firesc este să le solicităm.")

doc.add_heading("7. Limitări", 1)
bullets("În simulare, poziția robotului vine de la senzori ideali, fără erori.",
        "Masele și frecările sunt estimate, nu măsurate.",
        "Animația căutării are o viteză aleasă pentru vizibilitate. Nu arată timpul real de calcul.",
        "Hărțile sunt generate aleator, nu provin din clădiri reale.",
        "Robotul nu a fost construit fizic.")

doc.add_heading("8. Concluzii și pași următori", 1)
para("Pe hărțile testate, A* rămâne alegerea mai bună: verifică mult mai puține celule și găsește drumuri la fel de scurte. Ghidarea Grover, așa cum este publicată, nu creează un culoar de căutare.")
bullets("Cerem autorului datele și modul de alegere a marcajelor.", "Adăugăm erori de poziție în simulare.",
        "Alegem motoarele, bateria și electronica, apoi completăm modelul 3D pentru construcție.", style="List Number")

doc.add_heading("Anexă: cum se rulează", 1)
para("Sunt necesare uv și Webots R2025a. MitCad este necesar doar pentru modificarea robotului. Comenzile se dau din folderul proiectului:")
for line in ("uv sync", "uv run pytest", "uv run python experiments/article_replication.py", "uv run python webots/run.py", "uv run python webots/run.py --movies"):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent, p.paragraph_format.space_after = Cm(0.8), Pt(1)
    r = p.add_run(line)
    r.font.name, r.font.size = "Consolas", Pt(10)

doc.add_heading("Bibliografie", 1)
para("[1] J. Kołota, „Enhancing classical pathfinding via probabilistically guided search governed by Grover probability distributions”, Mechatronics, vol. 121, 103604, 2027 (online 10 septembrie 2026). doi.org/10.1016/j.mechatronics.2026.103604")
para("[2] „Provocările roboticii în perioada următoare”, raport, decembrie 2026, problema P033.")
doc.save(ROOT / "docs/Documentatie-Grover-robot.docx")
