# The AgBioTech Briefing

Daily interactive briefings on plant sciences, biotechnology and agriculture, compiled by a scheduled Claude routine.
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
    "ag":      []
  }
}
```

Text fields may contain inline HTML (`<i>` for species and gene names, entities such as `&amp;`). Use 10 items per section, three `notes`, and no em or en dashes in summaries.

`lead.pills` is optional: two or three short key figures shown under the lead headline, each
`{"text": "...", "kind": "accent" | "warn" | "plain"}`. Use `warn` for a caveat such as a model-system limit.

Do not add a `methods` field. Notes on the coverage window and verification are working notes for
whoever compiles the issue; they are not published and are not kept in this repository.
