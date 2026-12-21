"""Extract charge sheet and agent profiles verbatim from the asset pack docx.
Usage: python scripts/extract_assets.py "<path to docx>"
"""
import json, re, sys
import docx
from docx.oxml.ns import qn

def lines(path):
    d = docx.Document(path); out = []
    for el in d.element.body.iterchildren():
        if el.tag == qn('w:p'):
            out.append(''.join(t.text or '' for t in el.iter(qn('w:t'))))
        elif el.tag == qn('w:tbl'):
            for r in el.iter(qn('w:tr')):
                out.append(' | '.join(''.join(t.text or '' for t in c.iter(qn('w:t'))) for c in r.iter(qn('w:tc'))))
    return out

def section(L, start, end):
    i = L.index(start); j = L.index(end, i + 1) if end else len(L)
    return L[i:j]

L = lines(sys.argv[1])
# --- charge sheet
cs = section(L, "ASSET 01 · CHARGE SHEET", "ASSET 02 · ADVOCATE PROFILE")
table = {}
for ln in cs:
    if ' | ' in ln:
        k, v = ln.split(' | ', 1); table[k.strip()] = v.strip()
def between(a, b):
    i = cs.index(a); j = next(n for n in range(i + 1, len(cs)) if cs[n] in b)
    return [x for x in cs[i + 1:j] if x.strip()]
facts = between("Agreed factual record", {"ASSET 01 · CHARGE SHEET · CONTINUED"})
oq = between("Open questions", {"Note to the judges  Leave aside the general question of whether Daenerys was a good or evil person. Decide one thing only: was Jon justified in killing her at that moment, based on these facts."} | {x for x in cs if x.startswith("Note to the judges")})
rules = between("Rules for using evidence", {x for x in cs if x.startswith("Not allowed as evidence")})
rules += [x for x in cs if x.startswith("Not allowed as evidence")]
note = [x for x in cs if x.startswith("Note to the judges")]
sheet = {
  "case_id": table["Case ID"], "source": table["Source"],
  "defendant": table["Defendant"], "deceased": table["Deceased"],
  "what_happened": table["What happened"], "question": table["Question"],
  "allowed_verdicts": ["JUSTIFIED", "NOT JUSTIFIED"],
  "agreed_facts": facts, "open_questions": oq,
  "evidence_rules": rules, "note_to_judges": note,
}
json.dump(sheet, open('data/charge_sheet_TRB-JS-001.json', 'w'), indent=2, ensure_ascii=False)

# --- profiles: text of each asset section, verbatim
names = [("ASSET 02","jon"),("ASSET 03","tyrion"),("ASSET 04","daenerys"),
         ("ASSET 05","grey_worm"),("ASSET 06","judge_a"),("ASSET 07","judge_b"),("ASSET 08","judge_c")]
starts = [next(i for i, x in enumerate(L) if x.startswith(p + " ·")) for p, _ in names]
end = next(i for i, x in enumerate(L) if x == "SOURCES")
for (p, n), s, e in zip(names, starts, starts[1:] + [end]):
    body = [x for x in L[s:e] if x.strip()]
    open(f'prompts/{n}.md', 'w').write('\n'.join(body) + '\n')

# --- output formats, verbatim
fmt = section(L, "Required advocate output", "ASSET 01 · CHARGE SHEET")
open('prompts/output_formats.md', 'w').write('\n'.join(x for x in fmt if x.strip()) + '\n')
