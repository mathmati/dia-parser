# dia-parser

A standalone, stdlib-only parser for D-Flow FM `.dia` diagnostic logs.

Every D-Flow FM run writes a `.dia` file, and everyone greps it ad-hoc: did
the run finish, what was the first error, which solver version produced it.
This module parses that into a small frozen dataclass instead — ~140 lines,
zero dependencies, Python ≥ 3.10.

## What you get

- `parse_dia(path)` / `parse_dia_text(text)` → `DiaReport`
  - tag counts (INFO/WARN/ERROR/DEBUG)
  - error and warning messages in order of appearance
  - completion marker (`ok` flag)
  - solver version string
- `find_dia_files(directory)` → `.dia` files for a run / run tree

## Usage

```python
import sys; sys.path.insert(0, "package")
from dia_parser import parse_dia

report = parse_dia("path/to/run.dia")
if not report.ok:
    print(report.errors[0])
```

## Tests

18 self-contained tests, no fixtures beyond `tmp_path`:

```
python -m pytest tests/ -q
```

Verified green: 18 passed, Python 3.14.3, pytest 9.1.1 (Windows 11).

## Status

Proposed for inclusion in [Deltares/dfm_tools](https://github.com/Deltares/dfm_tools)
(discussion first, PR second). This repo is the reference copy linked from
that proposal.

## License

MIT — see [LICENSE](LICENSE).

---

*Prepared with AI assistance; reviewed and maintained by mathmati.*
