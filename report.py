import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches
from core import *

d = load("HHS_Unaccompanied_Alien_Children_Program.csv")
k, m, s, w = kpis(d), monthly(d), stagnation(d), day_type(d)
period = f"{d.date.min():%d %b %Y} to {d.date.max():%d %b %Y}"
best, worst = m.discharge_eff.idxmax(), m.discharge_eff.idxmin()
peak = m.backlog.idxmax()
findings = [
 f"{int(d.intake.sum()):,} children entered CBP custody, {int(d.transfers.sum()):,} were transferred and {int(d.discharges.sum()):,} were discharged ({period}).",
 f"Average discharge effectiveness per report was {d.discharge_eff.mean():.2%}. It was highest in {best:%b %Y} and lowest in {worst:%b %Y}.",
 f"The largest monthly net inflow to HHS was in {peak:%b %Y} ({int(m.backlog.max()):+,} children).",
 f"There were {len(s)} periods of 7 or more consecutive reports with transfers above discharges."]
if len(w) == 2:
    findings.append(f"Mean discharges per report: weekday {w.loc['Weekday','discharges']:.0f}, weekend {w.loc['Weekend','discharges']:.0f}.")
y = d.groupby(d.date.dt.year)[["intake","hhs","discharges","transfer_eff","discharge_eff"]].mean()
a, b = y.index[-2], y.index[-1]
findings.insert(1, f"Sharp shift between {a} and {b}: mean intake per report fell from {y.intake[a]:.0f} to {y.intake[b]:.0f} and mean HHS load from {y.hhs[a]:,.0f} to {y.hhs[b]:,.0f}.")
findings.insert(2, f"Efficiency fell despite the smaller load: transfer efficiency went from {y.transfer_eff[a]:.2f} to {y.transfer_eff[b]:.2f} and discharge effectiveness from {y.discharge_eff[a]:.2%} to {y.discharge_eff[b]:.2%}.")
recs = ["Track net backlog weekly and escalate when the 7-report average stays above an agreed threshold.",
        f"Investigate why discharge effectiveness fell in {b} although the care load was much smaller, starting with case age and sponsor vetting time.",
        "Review the process changes in the weakest and strongest months to find what differed.",
        "Record child-level entry and exit dates so that actual length of stay can be measured."]
limits = ["Transfers exceed apprehensions over the period, so the columns do not form a closed flow; throughput above 1 is not a success rate and may also reflect children already in care.", "Weekend reports are Sundays only and follow a reporting gap, so the weekday comparison needs caution.", "The data are aggregate counts, so individual delays cannot be measured; ratios are proxies for speed.",
          "Missing reporting days are not imputed.", "Results are descriptive and do not show causes."]

def table(doc, rows):
    t = doc.add_table(rows=0, cols=2); t.style = "Light Grid Accent 1"
    for a, b in rows:
        c = t.add_row().cells; c[0].text, c[1].text = a, b
def section(doc, title, items, style=None):
    doc.add_heading(title, 1)
    for i in items: doc.add_paragraph(i, style=style)
kp = [(n, f"{v:.3f}") for n, v in k.items()]

p = Document(); p.add_heading("Care Transition Efficiency and Placement Outcome Analytics", 0)
p.add_paragraph("Payal Mishra")
section(p, "Abstract", [f"This study treats the UAC Program as a three-stage pipeline (CBP custody, HHS care, sponsor placement) and measures its efficiency from {period}. " + findings[0]])
section(p, "Introduction", ["Aggregate custody counts are monitored, but process efficiency is rarely measured. This study asks how efficiently children move from CBP to HHS, whether discharges keep pace with inflows, when backlogs build and how outcomes change over time."])
section(p, "Data and Method", [f"{len(d)} reports were cleaned, de-duplicated by date and sorted. Transfer efficiency is transfers / CBP custody, discharge effectiveness is discharges / HHS care, throughput is discharges / intake, backlog is transfers minus discharges, and stability is 1 / (1 + coefficient of variation of discharge effectiveness)."])
p.add_heading("Exploratory Analysis", 1)
table(p, [("Measure","Mean / median / max")] + [(c, f"{d[c].mean():.0f} / {d[c].median():.0f} / {d[c].max():.0f}") for c in ["intake","cbp","transfers","hhs","discharges"]])
for col, title in [("hhs","Average HHS care load"),("discharge_eff","Discharge effectiveness"),("backlog","Monthly net backlog")]:
    plt.figure(figsize=(7,3)); plt.plot(m.index, m[col]); plt.title(title); plt.tight_layout(); plt.savefig(col+".png", dpi=150); plt.close()
    p.add_picture(col+".png", width=Inches(6))
p.add_paragraph("Yearly means per report"); table(p, [("Year","Intake / HHS load / Discharges")] + [(str(i), f"{r.intake:.0f} / {r.hhs:,.0f} / {r.discharges:.0f}") for i, r in y.iterrows()])
p.add_heading("Key Performance Indicators", 1); table(p, kp)
section(p, "Insights", findings, "List Bullet"); section(p, "Recommendations", recs, "List Bullet")
section(p, "Limitations", limits, "List Bullet")
section(p, "Conclusion", ["Measuring flow alongside capacity shows when the pipeline falls behind and where follow-up is needed."])
p.save("Research_Paper.docx")

e = Document(); e.add_heading("Executive Summary for Government Stakeholders", 0)
section(e, "Purpose", ["To show how reliably children move from CBP custody through HHS care to vetted sponsors."])
section(e, "Key findings", findings, "List Bullet"); e.add_heading("Indicators", 1); table(e, kp)
section(e, "Recommended actions", recs[:3], "List Bullet")
e.save("Executive_Summary.docx"); print("\n".join(findings))
