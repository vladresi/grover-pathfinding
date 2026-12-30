"""Build the Word report in Romanian or English. Numbers are read from results/*.csv.
uv run --with python-docx python docs/make_doc.py ro|en
"""
import csv
import io
import sys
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
AUTHOR = "Resiga Mircea Vlad"
EN = sys.argv[1:] == ["en"]
if not EN and sys.argv[1:] != ["ro"]:
    sys.exit("usage: make_doc.py ro|en")


def num(x, n=0):
    return f"{x:.{n}f}" if EN else f"{x:.{n}f}".replace(".", ",")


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
lang.set(qn("w:val"), "en-GB" if EN else "ro-RO")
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


FIGURE, TABLE = ("Figure", "Table") if EN else ("Figura", "Tabelul")
count = {FIGURE: 0, TABLE: 0}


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
    caption(FIGURE, text)


def table(text, header, rows, widths, strong=()):
    caption(TABLE, text, True)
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
    labels = ["Dijkstra", "A* (Euclidean)" if EN else "A* euclidian", "Grover"]
    here = [nodes["Dijkstra"], nodes[A], nodes[G]]
    there = [585.1, 295.6, 214.3]
    plt.rcParams.update({"font.size": 11, "font.family": "Calibri", "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    for shift, v, c, l in ((-0.2, there, "#B4BAC4", "Reported in the article" if EN else "Raportat în articol"),
                           (0.2, here, "#1F4E8C", "Our reimplementation" if EN else "Reimplementarea noastră")):
        ax.bar_label(ax.bar(np.arange(3) + shift, v, 0.38, color=c, label=l), fmt="%.0f", padding=3)
    ax.set_xticks(range(3), labels)
    ax.set_ylabel("Visited cells, mean" if EN else "Celule vizitate, în medie")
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
def romanian():
    doc.core_properties.title = "Căutare ghidată de algoritmul Grover pentru un robot mobil"
    doc.core_properties.author = ""
    doc.core_properties.language = "ro-RO"
    doc.add_paragraph("Căutare ghidată de algoritmul Grover pentru un robot mobil", style="Title")
    doc.add_paragraph(f"Reimplementare, model 3D și simulare. Problema P033, decembrie 2026, {AUTHOR}", style="Subtitle")

    doc.add_heading("Rezumat", 1)
    para("Un articol recent propune ca planificarea drumului unui robot să fie ghidată de probabilități calculate cu algoritmul cuantic Grover, simulat pe un calculator obișnuit. Am reimplementat metoda după ecuațiile publicate și am comparat-o cu algoritmii clasici.")
    para(f"**Nu am putut reproduce avantajul raportat.** Pe 300 de hărți, metoda vizitează în medie {num(nodes[G])} de celule, aproape la fel ca Dijkstra ({num(nodes['Dijkstra'])}) și de aproape trei ori mai multe decât A* ({num(nodes[A])}). Articolul raportează 214.")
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
    rows = [["Dijkstra", num(nodes["Dijkstra"]), "585"], ["A* euclidian", num(nodes[A]), "296"], ["A* octil", num(nodes["A* (octile)"]), "netestat"],
            ["Grover, un marcaj la țintă", num(nodes["Grover, goal marker"]), "neprecizat"], ["Grover, un marcaj pe bloc", num(nodes[G]), "214"],
            ["Grover, drum cunoscut dinainte", num(nodes["Grover, path known in advance"]), "netestat"]]
    table("Celule vizitate, în medie. Articolul nu spune ce marcaje a folosit pentru valoarea 214.", ["Metodă", "La noi", "În articol"], rows, [7.5, 3.5, 3.5], strong=(4,))
    picture(chart(), 13.5, "Celule vizitate: valorile din articol și cele obținute de noi.", "Grafic cu bare: Dijkstra, A* și Grover, în articol și la noi")
    bullets("Concluzia rămâne aceeași pentru obstacole dreptunghiulare sau împrăștiate, cu sau fără trecere pe la colțuri.",
            "Între 1 și 14 iterații, pe 100 de hărți, numărul mediu de celule variază doar între 752 și 755. Articolul arată un minim clar la 7.",
            f"Nici cu drumul corect cunoscut dinainte ({num(nodes['Grover, path known in advance'])} de celule) metoda nu ajunge la A*.")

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
        rows.append([str(i + 1), a["nodes"], g["nodes"], num(float(a["path_m"]), 2), num(float(g["path_m"]), 2), num(float(a["drive_s"])), num(float(g["drive_s"]))])
    rows.append(["Medie", num(mean("nodes", A)), num(mean("nodes", G)), num(mean("path_m", A), 2), num(mean("path_m", G), 2), num(mean("drive_s", A)), num(mean("drive_s", G))])
    table("Rezultatele din simulare.", ["Harta", "Celule A*", "Celule Grover", "Drum A* (m)", "Drum Grover (m)", "Timp A* (s)", "Timp Grover (s)"], rows, [1.8, 2.2, 2.5, 2.4, 2.8, 2.2, 2.5], strong=(5,))
    para("Ambele metode găsesc drumuri la fel de lungi. Timpii de mers diferă puțin, după numărul de viraje, nu pentru că una dintre metode ar conduce mai repede.")
    doc.add_heading("Obstacol necunoscut", 2)
    para("În alte două rulări, pe traseu a apărut o cutie care nu era pe hartă. Lidarul a detectat-o, iar robotul a replanificat o singură dată și a ocolit-o.")
    picture("results/media/surprise.png", 16.2, "Cutia roșie apare pe traseu, robotul se apropie, apoi o ocolește. Punctele portocalii arată drumul inițial.", "Trei cadre succesive cu robotul care ocolește o cutie roșie")
    para(f"Replanificarea a verificat {box[0]['replan_nodes']} de celule cu A* și {box[1]['replan_nodes']} cu Grover. Distanța minimă față de obstacole, în toate cele 12 rulări, a fost de {num(clear, 1)} cm.")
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


def english():
    doc.core_properties.title = "Grover-guided path search for a mobile robot"
    doc.core_properties.author = ""
    doc.core_properties.language = "en-GB"
    doc.add_paragraph("Grover-guided path search for a mobile robot", style="Title")
    doc.add_paragraph(f"Reimplementation, 3D model and simulation. Problem P033, December 2026, {AUTHOR}", style="Subtitle")

    doc.add_heading("Summary", 1)
    para("A recent article proposes to guide the path planning of a robot with probabilities computed by Grover's quantum algorithm, simulated on an ordinary computer. We reimplemented the method from the published equations and compared it with the classical algorithms.")
    para(f"**We could not reproduce the reported advantage.** On 300 maps, the method visits {num(nodes[G])} cells on average, almost as many as Dijkstra ({num(nodes['Dijkstra'])}) and nearly three times as many as A* ({num(nodes[A])}). The article reports 214.")
    para("We then modelled a mobile robot in MitCad and simulated it in Webots on the same maps. The robot reached the goal in all 12 runs without a collision, including the runs where an unknown obstacle appeared on its path.")

    doc.add_heading("1. The problem", 1)
    para("A mobile robot receives a map divided into free and occupied cells and has to find a short path to the goal. The classical algorithms differ in the number of cells they check:")
    bullets("**Dijkstra** searches in all directions and finds the shortest path.",
            "**A*** uses the estimated distance to the goal, so it checks fewer cells. If the estimate never exceeds the real distance, it still finds the shortest path.")
    para("The question of this project: does Grover-style guidance reduce the search further, compared with A*?")

    doc.add_heading("2. The method of the article", 1)
    para("Grover's algorithm starts with equal probabilities for all cells. Each iteration raises the probability of the marked cells. For N cells, M of them marked, the number of iterations is:")
    formula("r = ⌊(π/4) · √(N/M)⌋")
    para("For a block of 10 × 10 cells with a single marker, r = 7. The probability P then enters the cost of every step, where w is the step length (1 or √2) and γ = 1:")
    formula("Cost(n) = cost(current) + w(current, n) + γ · (1 − P(n))")
    doc.add_heading("Why the guidance has little effect", 2)
    para("The simulation produces only **two values** of the probability: one for the marked cells and one for all the others. With a single marker, almost every step gets the same penalty. No “corridor” towards the goal appears, and the search behaves almost like Dijkstra.")
    para("The article does not say how the markers are chosen. We tried three variants: the goal alone, one marker in every 10 × 10 block on the direct route and, as an ideal limit, the whole correct path known in advance.")

    doc.add_heading("3. The experiment", 1)
    para("The conditions follow the article: 30 × 30 maps, rectangular obstacles on about 15% of the area, movement in 8 directions, from corner to corner. We used 300 maps; the article used 30.")
    rows = [["Dijkstra", num(nodes["Dijkstra"]), "585"], ["A* (Euclidean)", num(nodes[A]), "296"], ["A* (octile)", num(nodes["A* (octile)"]), "not tested"],
            ["Grover, one marker at the goal", num(nodes["Grover, goal marker"]), "not specified"], ["Grover, one marker per block", num(nodes[G]), "214"],
            ["Grover, path known in advance", num(nodes["Grover, path known in advance"]), "not tested"]]
    table("Visited cells, mean. The article does not say which markers it used for the value 214.", ["Method", "Here", "Article"], rows, [7.5, 3.5, 3.5], strong=(4,))
    picture(chart(), 13.5, "Visited cells: the values of the article and ours.", "Bar chart: Dijkstra, A* and Grover, in the article and here")
    bullets("The conclusion is the same for rectangular or scattered obstacles, with or without cutting corners.",
            "Between 1 and 14 iterations, on 100 maps, the mean number of cells only varies between 752 and 755. The article shows a clear minimum at 7.",
            f"Even with the correct path known in advance ({num(nodes['Grover, path known in advance'])} cells), the method does not match A*.")

    doc.add_heading("4. The 3D model", 1)
    para("The robot is a parametric MitCad model: its dimensions are parameters, and the model is rebuilt automatically when one of them changes. The simulation reads the same parameters, so the simulated robot has the dimensions of the drawn one.")
    picture("cad/export/views.png", 16.2, "The assembled robot (left) and its interior with the top hidden (right): the battery and a motor. MitCad renderings.", "Blue cylindrical robot with two wheels and a lidar, then the same robot without its top")
    table("Main dimensions.", ["Part", "Value"], [["Overall size (diameter × height)", "160 × 112 mm"], ["Wheels (diameter × width)", "65 × 14 mm"], ["Distance between the wheels", "124 mm"],
          ["Ball casters", "2 × Ø18 mm"], ["Lidar (diameter × height)", "70 × 34 mm"]], [8, 5])
    para("The MitCad check finds no overlap between the 11 parts. The base plate, the electronics bay, the top deck and the wheel are also exported as STL files for 3D printing.")
    para("**This is a digital prototype.** Screws, motor mounts, wiring and the electronics board are missing. The motors, the battery and the lidar are simplified volumes, not commercial models.")

    doc.add_heading("5. Simulation in Webots", 1)
    para("We used the first five maps of the experiment and did not choose them by their results. A cell is 25 cm wide, so the room measures 7.5 × 7.5 m. On every map the robot drove once with A* and once with Grover.")
    picture("results/media/comparison.png", 16.2, "The same map: A* (left) and Grover (right). Blue: checked cells. Orange: the chosen path. Green: start. Red: goal.", "Two views of the simulation; on the right almost the whole floor is blue")
    rows = []
    for i in range(5):
        a, g = (next(r for r in normal if r["map"] == str(i) and r["planner"] == p) for p in (A, G))
        rows.append([str(i + 1), a["nodes"], g["nodes"], num(float(a["path_m"]), 2), num(float(g["path_m"]), 2), num(float(a["drive_s"])), num(float(g["drive_s"]))])
    rows.append(["Mean", num(mean("nodes", A)), num(mean("nodes", G)), num(mean("path_m", A), 2), num(mean("path_m", G), 2), num(mean("drive_s", A)), num(mean("drive_s", G))])
    table("Simulation results.", ["Map", "Cells, A*", "Cells, Grover", "Path, A* (m)", "Path, Grover (m)", "Time, A* (s)", "Time, Grover (s)"], rows, [1.8, 2.2, 2.5, 2.4, 2.8, 2.2, 2.5], strong=(5,))
    para("Both methods find paths of equal length. The driving times differ slightly with the number of turns, not because one method drives faster.")
    doc.add_heading("Unknown obstacle", 2)
    para("In two further runs, a box that was not on the map appeared on the path. The lidar detected it, and the robot planned again once and drove around it.")
    picture("results/media/surprise.png", 16.2, "The red box appears on the path, the robot approaches, then drives around it. The orange dots show the first path.", "Three successive frames of the robot driving around a red box")
    para(f"Planning again checked {box[0]['replan_nodes']} cells with A* and {box[1]['replan_nodes']} with Grover. The smallest distance to an obstacle, over all 12 runs, was {num(clear, 1)} cm.")
    para("As a control, we repeated the run with the lidar ignored. The robot touched the box and the program recorded 4 contacts. Collision detection therefore works, which makes the result “no collisions” credible.")

    doc.add_heading("6. Notes on the sources", 1)
    bullets("**The P033 report describes another formula.** The report adds −log P to the heuristic. The article adds 1 − P to the cost of every step. We also tested the formula of the report: it does not beat A* either.",
            "**Path length.** In Fig. 2 of the article the path goes from (0, 0) to (29, 29), so it is at least 29·√2 ≈ 41.01 long. Table 1 gives a mean of 40.82 for Dijkstra. The table may use other start and goal cells.",
            "**Fig. 3 of the article** shows about 950 visited cells at 14 iterations, on a map with 900 cells.",
            "**Our maps are not identical to the author's.** The results of the classical algorithms differ too, above all A* with the Manhattan distance.")
    para("These notes **do not prove that the article is wrong**. The author's code may do something that the text does not describe. The article offers its data on request, and the natural next step is to ask for them.")

    doc.add_heading("7. Limitations", 1)
    bullets("In the simulation, the position of the robot comes from ideal sensors, without errors.",
            "Masses and friction are estimated, not measured.",
            "The search animation runs at a speed chosen for visibility. It does not show the real computing time.",
            "The maps are generated at random and do not come from real buildings.",
            "The robot has not been built.")

    doc.add_heading("8. Conclusions and next steps", 1)
    para("On the tested maps, A* remains the better choice: it checks far fewer cells and finds paths that are just as short. Grover guidance, as published, does not create a search corridor.")
    bullets("Ask the author for the data and for the way the markers are chosen.", "Add position errors to the simulation.",
            "Choose the motors, the battery and the electronics, then complete the 3D model for construction.", style="List Number")

    doc.add_heading("Appendix: how to run it", 1)
    para("uv and Webots R2025a are required. MitCad is only needed to change the robot. Run the commands from the project folder:")
    for line in ("uv sync", "uv run pytest", "uv run python experiments/article_replication.py", "uv run python webots/run.py", "uv run python webots/run.py --movies"):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent, p.paragraph_format.space_after = Cm(0.8), Pt(1)
        r = p.add_run(line)
        r.font.name, r.font.size = "Consolas", Pt(10)

    doc.add_heading("References", 1)
    para("[1] J. Kołota, “Enhancing classical pathfinding via probabilistically guided search governed by Grover probability distributions”, Mechatronics, vol. 121, 103604, 2027 (online 10 September 2026). doi.org/10.1016/j.mechatronics.2026.103604")
    para("[2] “Provocările roboticii în perioada următoare” (Challenges of robotics in the coming period, in Romanian), report, December 2026, problem P033.")


(english if EN else romanian)()
doc.save(ROOT / "docs" / ("Grover-robot-report.docx" if EN else "Documentatie-Grover-robot.docx"))
