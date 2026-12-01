# Changelog

## Documentation update — 1 December 2026

- README: plain description with search terms, Windows quick start, usage, how it works, real test results, project structure, roadmap and limits.
- Search and sharing: page title, meta description, Open Graph and Twitter tags, canonical URL, robots.txt, sitemap.xml and a 1280x640 social preview image.

## 0.1.0 (1 December 2026)

- Plain-text task list with durations, deadlines, priorities, tags and Markdown checkboxes.
- Earliest-deadline-first planning into working hours with focus blocks and breaks, around
  busy times read from .ics calendar exports.
- Warnings for late and overflowing tasks, shown before the plan; `--strict` exit code.
- `dayblocks plan` (text and .ics output) and `dayblocks next` (one next step).
- 17 tests and a benchmark of three task orders on 2,000 synthetic weeks.
