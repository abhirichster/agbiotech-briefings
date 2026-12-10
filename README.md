# The AgBioTech Briefing

Daily interactive briefings on plant sciences, biotechnology, agriculture, new methods, seed technology and plant disease diagnostics, compiled by a scheduled Claude routine.
Live site: https://abhirichster.github.io/agbiotech-briefings/

## Layout

- `data/briefing_YYYY_MM_DD.json`: the content of each issue (source of truth).
- `briefings/briefing_YYYY_MM_DD.html`: rendered, self-contained daily pages (do not edit by hand).
- `index.html`: archive page, rendered from the same data.
- `scripts/render.py`: renders every issue plus the index. Run `python3 scripts/render.py`.

## Data format

```json
{
  "date": "2026-10-20",
  "lead": {"title": "...", "url": "...", "summary": "...",
           "pills": [{"text": "Up to 32.9% efficiency", "kind": "accent"}],
           "notes": [{"label": "Plant science", "text": "..."}]},
  "sections": {
    "plant":   [{"date": "2026-10-20", "source": "Nature Plants", "url": "...", "title": "...", "summary": "..."}],
    "biotech": [],
    "ag":      [],
    "methods": [],
    "seed":    [],
    "diagnostics": []
  }
}
```

Sections, in display order:

| Key | Tab | Scope |
| --- | --- | --- |
| `plant` | Plant Sciences | Physiology, genomics, pathology and development |
| `biotech` | Biotechnology | Gene editing, biologicals, regulation and industry |
| `ag` | Agriculture | Crops, markets, policy and the prairie harvest |
| `methods` | New Methods | Papers whose main contribution is a new method, tool, protocol, software, database or phenotyping approach |
| `seed` | Seed Technology | Dormancy, germination, vigour and longevity, seed treatments and coatings, hybrid seed systems, seed quality and health testing, seed regulation and the seed trade |
| `diagnostics` | Disease Diagnostics | Detecting, identifying and tracking plant pathogens: LAMP, RPA and CRISPR assays, sensors, imaging and AI disease recognition, surveillance, first reports and quarantine detections |

Each item belongs in one section only. Pathogen detection goes in `diagnostics`, not `methods`; seed testing goes in `seed`.

Text fields may contain inline HTML (`<i>` for species and gene names, entities such as `&amp;`). Use 20 items per section (all six sections), three `notes`, and no em or en dashes in summaries.

Issues from before 10 December 2026 have only `plant`, `biotech` and `ag` with 10 items each; the renderer shows only the sections an issue contains.

`lead.pills` is optional: two or three short key figures shown under the lead headline, each
`{"text": "...", "kind": "accent" | "warn" | "plain"}`. Use `warn` for a caveat such as a model-system limit.

Do not add a top-level `methods` field (the `methods` section above is the New Methods reading list, not a
compiler's note). Notes on the coverage window and verification are working notes for
whoever compiles the issue; they are not published and are not kept in this repository.
