# Adding a rule set to the cauldron

The cauldron grows by folding in review rules from new sources. Each addition keeps the same shape, so the planner and the workflow keep working without change.

## Before copying

1. Read the source's license. Use only a source whose license allows redistribution, and record its copyright line and license name exactly.
2. Get the maintainer's explicit approval to copy the source with attribution; without it, nothing from the source goes in.
3. Read the source in full: its rule texts, prompts, file-type maps and ignore lists. Note where its rules overlap pages already here; both stay, each under its own source.

## Copying pages

- Copy each rule document word for word into one page, in the area for its kind of file: application, mobile, functional, scientific or systems languages, web templates, data and schemas, build manifests, infrastructure and CI, shell scripting, smart contracts, hardware description, or localization. A new kind of file gets a new area.
- Give the page a title line starting with `#` unless the document has its own, and end it with one line naming the file types it applies to, the source file and line range, the license, and that it is copied word for word.
- The only change allowed outside code fences is writing each em dash as a hyphen; the last line says how many were changed.
- Keep each page under 100 lines. Split a longer document at its section headings into topic pages, never inside a code fence, and route a file type to every part.
- Copy prompts, templates and checklists inside a fenced block, unchanged, in the source's guidance folder.
- Never reword, merge or shorten a copied rule. A conflict between sources is settled during the review, as [running the review](running-the-review.md) says.

## Wiring a page in

1. Add a rule to [the rule map](../../assets/rule-map.json), above any broader pattern that would match first.
2. Add the file extension to `reviewable_extensions` in [the exclusion list](../../assets/review-exclusions.json) when it is new, and add the source's test, generated, dependency or build patterns to the matching group.
3. Add a route to the area's `INDEX.md` and an entry to its `topics.json`.
4. Add the source to [source provenance](../source-provenance.md) and to the `NOTICE` file, with its copyright, license and what was copied. Bundle the license text under `assets/licenses/` when the license requires its text to travel with copies.
5. Run the self-tests: `python -m unittest discover -s scripts/tests`. They fail when a mapped page is missing or a rule page is not mapped.

## Review method sources

Guidance on how to review, rather than what to check in one file type, goes into the source's guidance folder, with a row in the term tables of the workflow pages that use it.

## Adapting a source's principles

When a source is worth learning from but its text should not travel word for word, restate its principles in this skill's own words instead of copying:

- Read the source in full, then write each principle afresh: new sentences, this skill's terms and examples, and no copied phrasing outside code identifiers.
- Merge principles that several sources share into one statement, and leave out what is tied to the source's own product, such as its tools, output formats or model names.
- Put method guidance in [the review method](../review-method/INDEX.md), defect patterns that cross languages in [the cross-cutting checks](../cross-cutting-checks/INDEX.md), and per-language traps in `references/language-traps/`, mapped in the rule map beside the language's own pages.
- End each page with one line naming each source, its repository and license, and saying that its principles are restated in this skill's words.
- Record the source and what was adapted in [source provenance](../source-provenance.md). `NOTICE` lists copied material only, so it stays unchanged.
