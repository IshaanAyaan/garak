"""Assemble results/DETECTOR_RELIABILITY.md from report_template.md and results/tables.md.

Each ``<!-- include: NAME -->`` line in the template is replaced by the section of
tables.md that ``render_tables.py`` wrote under ``<!-- section: NAME -->``. The
script refuses to write the report while a ``TODO`` marker or an unknown include
remains.

Usage: python assemble_report.py
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent.parent / "results"


def sections(text):
    out, name, buf = {}, None, []
    for line in text.splitlines():
        m = re.fullmatch(r"<!-- section: (\w+) -->", line)
        if m:
            if name:
                out[name] = "\n".join(buf).strip("\n")
            name, buf = m.group(1), []
        elif name:
            buf.append(line)
    if name:
        out[name] = "\n".join(buf).strip("\n")
    return out


def main():
    template = (HERE / "report_template.md").read_text(encoding="utf-8")
    tables = sections((RESULTS / "tables.md").read_text(encoding="utf-8"))
    missing = []

    def sub(m):
        name = m.group(1)
        if name not in tables:
            missing.append(name)
            return m.group(0)
        return tables[name]

    report = re.sub(r"^<!-- include: (\w+) -->$", sub, template, flags=re.M)
    todos = sorted(set(re.findall(r"\b[A-Z_]*TODO\b", report)))
    if missing or todos:
        sys.exit(f"not written: unknown includes {missing}, open markers {todos}")
    header = "<!-- assembled by research/detector_reliability/assemble_report.py from report_template.md and tables.md -->\n\n"
    (RESULTS / "DETECTOR_RELIABILITY.md").write_text(header + report, encoding="utf-8")
    print(f"wrote {RESULTS / 'DETECTOR_RELIABILITY.md'}")


if __name__ == "__main__":
    main()
