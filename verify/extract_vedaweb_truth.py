"""
Extract scholarly ground truth from the downloaded VedaWeb TEI files (corpora/vedaweb_rv_book_XX.tei):
  - aufrecht : Samhita text in Latin transliteration (no metrical restoration)
  - vnh      : van Nooten & Holland metrically restored text (restored syllable counts)
  - zurich   : per-token (surface, Grassmann lemma, grammatical class) annotation by the Zurich team
Writes corpora/vedaweb_truth.json  {"02.001.01": {"auf": [...], "vnh": [...], "tok": [[surface, lemma, gramm], ...]}}
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = "{http://www.tei-c.org/ns/1.0}"
XMLID = "{http://www.w3.org/XML/1998/namespace}id"
ID_RE = re.compile(r"^b(\d+)_h(\d+)_(\d+)$")


def main() -> None:
    out = {}
    for book in range(1, 11):
        path = ROOT / "corpora" / f"vedaweb_rv_book_{book:02d}.tei"
        n_before = len(out)
        for _, el in ET.iterparse(path, events=("end",)):
            if el.tag != NS + "div" or el.get("type") != "stanza":
                continue
            m = ID_RE.match(el.get(XMLID, ""))
            if not m:
                el.clear()
                continue
            key = f"{int(m.group(1)):02d}.{int(m.group(2)):03d}.{int(m.group(3)):02d}"
            rec = {"auf": [], "vnh": [], "tok": []}
            for lg in el.findall(NS + "lg"):
                src = lg.get("source")
                if src in ("aufrecht", "vnh"):
                    k = "auf" if src == "aufrecht" else "vnh"
                    for l in lg.findall(NS + "l"):
                        if l.text and l.text.strip():
                            rec[k].append(l.text.strip())
                elif src == "zurich":
                    for fs in lg.iter(NS + "fs"):
                        if fs.get("type") != "zurich_info":
                            continue
                        surf = lemma = gramm = None
                        for f in fs.findall(NS + "f"):
                            nm = f.get("name")
                            if nm == "surface":
                                s = f.find(NS + "string")
                                surf = s.text if s is not None else None
                            elif nm == "gra_lemma":
                                s = f.find(NS + "string")
                                lemma = s.text if s is not None else None
                            elif nm == "gra_gramm":
                                s = f.find(NS + "symbol")
                                gramm = s.get("value") if s is not None else None
                        if surf and lemma:
                            rec["tok"].append([surf, lemma, gramm])
            out[key] = rec
            el.clear()
        print(f"book {book:02d}: {len(out) - n_before} stanzas", flush=True)
    (ROOT / "corpora" / "vedaweb_truth.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("total stanzas:", len(out))


if __name__ == "__main__":
    main()
