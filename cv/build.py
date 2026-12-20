"""Builds my tailored one-page CVs as PDFs, set in Carlito (the font of my earlier CVs).

Run from the site folder:   python cv/build.py

Every CV is made from the same facts below. Each version only picks its own areas of
interest, courses, skill order and section order, so a fix made once shows up in all of them.

Writes cv/Micheal_Adediran_CV_<Version>.pdf for each version, and copies the automotive one to
public/portfolio/Micheal_Adediran_CV.pdf (the CV the website shows). After that, run
`python scripts/prep-docs.py cv` to refresh the CV picture on the site.

Needs Microsoft Edge (it prints the PDFs). No Python packages beyond the standard library.
"""
import base64
import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
BUILD = HERE / ".build"
FONTS = HERE / "fonts"  # Carlito (SIL Open Font License, see fonts/OFL.txt): Calibri's spacing
SITE_CV = "automotive"  # the version the website links to

EDGE = next(
    (p for p in (
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe",
    ) if p.exists()),
    None,
)

# ---------------------------------------------------------------- shared facts

NAME = "Micheal T. Adediran"
CONTACT = [
    ("Lagos, Nigeria", None),
    ("+234 704 068 4933", "tel:+2347040684933"),
    ("michealadedirann@gmail.com", "mailto:michealadedirann@gmail.com"),
]
LINKS = [
    ("mikedoesrobots.com", "https://mikedoesrobots.com"),
    ("linkedin.com/in/michealadediran1885", "https://linkedin.com/in/michealadediran1885"),
    ("github.com/brickflows", "https://github.com/brickflows"),
]
AVAILABILITY = (
    "Available for 6-month SIWES industrial training from March 2027; "
    "signed SIWES recommendation letter available"
)

DEGREE = ("BSc Mechanical Engineering, University of Lagos", "400 Level", "Expected 2028")

SKILLS = {
    "cad": ("CAD", "SolidWorks (CSWP certified; Weldments, Sheet Metal), AutoCAD, PTC Creo Parametric (surfacing), Autodesk Fusion"),
    "sim": ("Simulation", "ANSYS Mechanical (static structural, fatigue), ANSYS Fluent, SolidWorks Simulation, MSC Adams"),
    "hands": ("Hands-on", "engine strip-down and reassembly, inspection against tolerances, 3D printing"),
    "proto": ("Prototyping and rendering", "3D printing (fit checks and reprints), Blender rendering"),
    "methods": ("Methods", "hand-calculation checks of FEA, validation against reference data, Goodman fatigue, "
                "Lewis/AGMA gear rating, design for manufacture, engineering drawings"),
    "code": ("Programming and software", "Python, MATLAB, Microsoft Excel, Word and PowerPoint"),
}

EXPERIENCE = {
    "grid": {
        "title": "Research Volunteer, Decentralised Grid Task Force",
        "where": "University of Lagos",
        "when": "2026 – present",
        "note": "Institutional Design for Circular Battery Systems in Electrified Transport Transitions: "
                "A Global South Implementation Architecture. Supervisor: Assoc. Prof. Modupe A. Onitiri. "
                "In coordination with Fraunhofer ISI, Germany.",
        "points": [
            "Mapping the operational and planned energy storage capacity of solar mini-grids and commercial "
            "microgrids across Nigeria, and collecting sizing and inverter-interface data to assess second-life "
            "EV batteries for grid storage.",
        ],
    },
    "mechanic": {
        "title": "Mechanic Apprentice, D’leye Automobile",
        "where": "Lagos",
        "when": "May – Oct 2022",
        "points": [
            "Stripped down, inspected and rebuilt engines and other vehicle systems under supervision over six "
            "months, checking worn parts against tolerances before reassembly.",
        ],
    },
}

PROJECTS = {
    "moto": {
        "title": "198-Part Motorcycle: Design, FEA and Manufacturing Study",
        "link": ("github.com/brickflows/motorcycle", "https://github.com/brickflows/motorcycle"),
        "when": "2026",
        "points": {
            "model": "Modelled and assembled a 198-part twin-cylinder motorcycle in SolidWorks (Weldments frame, "
                     "engine, 5-speed gearbox, suspension); surfaced the bodywork and fuel tank in Creo Parametric.",
            "frame": "Redesigned the frame after ANSYS FEA found its most stressed regions, cutting peak stress by 76%.",
            "trans": "Transmission: matched the output shaft and swingarm results to hand calculations within 3% "
                     "(shaft fatigue FoS 1.74, Goodman); rejected a mesh-singularity peak and showed by Lewis and "
                     "AGMA checks that the first-gear teeth were undersized.",
            "make": "Wrote manufacturing plans and dimensioned drawings for the carburised 8620 steel output shaft "
                    "and the cast A356-T6 aluminium engine case.",
        },
    },
    "wing": {
        "title": "Wing in Ground Effect: CFD Study",
        "link": ("github.com/brickflows/front-wing-ground-effect", "https://github.com/brickflows/front-wing-ground-effect"),
        "when": "2026",
        "points": {
            "sweep": "Simulated an inverted NACA 4412 wing at 11 heights above a moving ground in ANSYS Fluent "
                     "(2D RANS, k-ω SST), after validating the model against reference lift and drag data.",
            "result": "Downforce rose 47% as the gap closed, then stalled; traced the stall to flow separation at "
                      "57% of the chord and recommended a 0.20–0.25 h/c ride-height window.",
        },
    },
}

AWARDS = {
    "navi": "<b>NAVI smart navigation cane</b> (team of 4): Top 2 in Nigeria and top 10 in Africa, AAKRUTI "
            "Innovation Competition 2026 (Dassault Systèmes). Ran the structural simulations and renders, then "
            "led the mechanical design and 3D printing.",
    "transidime": "<b>Transidime plug-in translation hub</b> (team): 3rd place and a grant, Innovate Local 2025. "
                  "Designed the 3D-printed enclosure; after the first print cracked, thickened the wall from 1 mm "
                  "to 2.5 mm and added 0.5 mm cover clearance.",
    "healthmate": "<b>HealthMate AI medical assistant</b> (team lead): 2nd place, AI Campus Network Hackathon 2025, "
                  "Centre for Journalism Innovation and Development (CJID). Press coverage: "
                  '<a href="https://thenationonlineng.net/cjid-launches-ai-campus-network-to-train-10000-young-africans-by-2030/">The Nation</a>.',
    "bursary": "<b>Ogun State bursary award</b> (₦50,000) for undergraduate study.",
}

LEADERSHIP = [
    "Public Relations Officer (2026) and Campus Ambassador (2025), Lagos SolidWorks User Group: coordinated "
    "student community events across Lagos campuses and ran SolidWorks seminars for 150 students.",
    "SolidWorks tutor, University of Lagos Faculty of Engineering (2026): ran a tutorial series for coursework and exams.",
    "Graduate, One Million Leaders Africa (OMLA) leadership and social-innovation fellowship training (2026).",
]

# ---------------------------------------------------------------- the versions

VERSIONS = {
    "automotive": {
        "interests": [
            ("Vehicle design and assembly", "frames, chassis and suspension, from CAD model to production-line fitment"),
            ("Powertrain and drivetrain", "gearboxes, shafts and how the parts work together"),
            ("Vehicle simulation", "FEA and CFD, checked against hand calculations before they are trusted"),
        ],
        "courses": "Mechanics of Machines, Design of Machine Elements, Strength of Materials, Manufacturing Processes",
        "skills": ["cad", "sim", "hands", "methods", "code"],
        "order": ["projects", "experience", "awards", "leadership"],
        "moto": ["model", "frame", "trans", "make"],
        "wing": ["sweep", "result"],
        "experience": ["mechanic", "grid"],
        "awards": ["navi", "transidime", "healthmate", "bursary"],
    },
    "energy": {
        "interests": [
            ("Mechanical equipment", "how plant is designed, inspected and kept running safely"),
            ("Rotating equipment and power transmission", "shafts, gears and fatigue life"),
            ("Energy storage", "second-life EV batteries for solar mini-grids and microgrids"),
        ],
        "courses": "Thermodynamics, Fluid Mechanics, Strength of Materials, Mechanics of Machines, "
                   "Manufacturing Processes",
        "skills": ["cad", "sim", "hands", "methods", "code"],
        "order": ["experience", "projects", "awards", "leadership"],
        "moto": ["model", "trans", "frame", "make"],
        "wing": ["sweep", "result"],
        "experience": ["grid", "mechanic"],
        "awards": ["navi", "transidime", "healthmate", "bursary"],
    },
    "design": {
        "interests": [
            ("Product and mechanical design", "CAD, surface modelling and design for manufacture"),
            ("Prototyping", "3D printing, fit checks and design changes after each print"),
            ("Structural simulation", "FEA and fatigue, validated by hand calculation"),
        ],
        "courses": "Design of Machine Elements, Strength of Materials, Continuum Mechanics, Manufacturing Processes",
        "skills": ["cad", "sim", "proto", "methods", "code"],
        "order": ["projects", "awards", "experience", "leadership"],
        "moto": ["model", "frame", "make", "trans"],
        "wing": ["sweep", "result"],
        "experience": ["mechanic", "grid"],
        "awards": ["navi", "transidime", "healthmate", "bursary"],
    },
}

# ---------------------------------------------------------------- page

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; color: #000; font: 10pt/1.22 'Carlito', Calibri, sans-serif; }
.page { width: 210mm; padding: 10mm 14mm 7mm; }
a { color: #1a56db; text-decoration: underline; text-underline-offset: 1.5pt; text-decoration-thickness: 0.5pt; }
header { text-align: center; }
h1 { margin: 0 0 1pt; font-size: 20pt; font-weight: 700; line-height: 1.1; text-transform: uppercase; }
.line { margin: 0; }
.line i { font-style: normal; padding: 0 4pt; }
.avail { margin: 1pt 0 0; font-style: italic; }
h2 { margin: 6.5pt 0 2.5pt; padding-bottom: 1pt; border-bottom: 0.75pt solid #000;
     font-size: 10.5pt; font-weight: 700; text-transform: uppercase; }
p { margin: 0; }
.row { display: flex; justify-content: space-between; gap: 14pt; margin-top: 3pt; }
.row:first-of-type { margin-top: 0; }
.row .when { white-space: nowrap; }
.note { font-style: italic; }
ul { margin: 0.5pt 0 0; padding-left: 13pt; list-style: none; }
li { margin: 0 0 1.2pt; position: relative; }
li::before { content: '•'; position: absolute; left: -8pt; }
.skills p { margin-bottom: 1.2pt; }
.bar { padding: 0 4pt; }
"""


def font_faces():
    faces = []
    for name, weight, style in (
        ("Carlito-Regular.ttf", 400, "normal"),
        ("Carlito-Bold.ttf", 700, "normal"),
        ("Carlito-Italic.ttf", 400, "italic"),
        ("Carlito-BoldItalic.ttf", 700, "italic"),
    ):
        data = base64.b64encode((FONTS / name).read_bytes()).decode()
        faces.append(
            f"@font-face {{ font-family: 'Carlito'; font-weight: {weight}; font-style: {style}; "
            f"src: url(data:font/ttf;base64,{data}) format('truetype'); }}"
        )
    return "\n".join(faces)


def e(text):
    return html.escape(text, quote=False)


def link(label, href):
    return f'<a href="{html.escape(href)}">{e(label)}</a>' if href else e(label)


def head_row(title, where, when, url=None):
    left = f"<b>{e(title)}</b>"
    if where:
        left += f", {e(where)}"
    if url:
        left += f'<span class="bar">|</span>{link(*url)}'
    return f'<div class="row"><span>{left}</span><span class="when">{e(when)}</span></div>'


def bullets(items, raw=False):
    return "<ul>" + "".join(f"<li>{i if raw else e(i)}</li>" for i in items) + "</ul>"


def section_projects(v):
    out = ["<h2>Independent engineering projects</h2>"]
    for key in ("moto", "wing"):
        p = PROJECTS[key]
        out.append(head_row(p["title"], None, p["when"], p["link"]))
        out.append(bullets([p["points"][k] for k in v[key]]))
    return "".join(out)


def section_experience(v):
    out = ["<h2>Experience</h2>"]
    for key in v["experience"]:
        x = EXPERIENCE[key]
        out.append(head_row(x["title"], x["where"], x["when"]))
        if x.get("note"):
            out.append(f'<p class="note">{e(x["note"])}</p>')
        out.append(bullets(x["points"]))
    return "".join(out)


def section_awards(v):
    return "<h2>Team projects and awards</h2>" + bullets([AWARDS[k] for k in v["awards"]], raw=True)


def section_leadership(v):
    return "<h2>Leadership and teaching</h2>" + bullets(LEADERSHIP)


SECTIONS = {
    "projects": section_projects,
    "experience": section_experience,
    "awards": section_awards,
    "leadership": section_leadership,
}


def page(v):
    sep = "<i>|</i>"
    contact = sep.join(link(*c) for c in CONTACT)
    links = sep.join(link(*l) for l in LINKS)
    interests = "".join(f"<li><b>{e(a)}:</b> {e(b)}</li>" for a, b in v["interests"])
    skills = "".join(f"<p><b>{e(SKILLS[k][0])}:</b> {e(SKILLS[k][1])}</p>" for k in v["skills"])
    degree, level, when = DEGREE
    body = f"""
<header>
  <h1>{e(NAME)}</h1>
  <p class="line">{contact}</p>
  <p class="line">{links}</p>
  <p class="avail">{e(AVAILABILITY)}</p>
</header>
<h2>Areas of interest</h2>
<ul class="interests">{interests}</ul>
<h2>Education</h2>
<div class="row"><span><b>{e(degree)}</b> ({e(level)})</span><span class="when">{e(when)}</span></div>
<p>Relevant courses: {e(v["courses"])}.</p>
<h2>Technical skills</h2>
<div class="skills">{skills}</div>
{"".join(SECTIONS[s](v) for s in v["order"])}
"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{e(NAME)}: CV</title>
<style>{font_faces()}{CSS}</style></head>
<body><div class="page">{body}</div></body></html>"""


def main(names):
    if EDGE is None:
        sys.exit("Microsoft Edge not found; it is used to print the PDFs.")
    BUILD.mkdir(exist_ok=True)
    for name in names:
        v = VERSIONS[name]
        src = BUILD / f"cv_{name}.html"
        src.write_text(page(v), encoding="utf-8")
        out = HERE / f"Micheal_Adediran_CV_{name.capitalize()}.pdf"
        subprocess.run(
            [str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={BUILD / 'edge'}", f"--print-to-pdf={out}", src.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120,
        )
        pages = len(re.findall(rb"/Type\s*/Page\b(?!s)", out.read_bytes()))
        print(f"{out.name}: {pages} page(s), {out.stat().st_size / 1024:.0f} KB")
        if pages != 1:
            print("  ^ runs past one page: shorten a bullet in this version")
    if SITE_CV in names:
        shutil.copyfile(HERE / f"Micheal_Adediran_CV_{SITE_CV.capitalize()}.pdf",
                        SITE / "public" / "portfolio" / "Micheal_Adediran_CV.pdf")
        shutil.copyfile(HERE / f"Micheal_Adediran_CV_{SITE_CV.capitalize()}.pdf",
                        SITE / "public" / "portfolio" / "Micheal_Adediran_CV_NG.pdf")
        print(f"Website CV updated from the {SITE_CV} version.")


if __name__ == "__main__":
    main(sys.argv[1:] or list(VERSIONS))
