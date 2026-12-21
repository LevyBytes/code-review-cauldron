![Code Review Cauldron](assets/crcauldron.png)

**Everything goes in the pot.** Code Review Cauldron is a shared collection of code review rules, prompts and lessons from real bugs. When a bug slips through review, you can [share the check that would have caught it](#contributing) so the next reviewer knows what to look for.

Claude Code, Codex and other coding agents can draw on 70 rule documents from [Open Code Review](https://github.com/alibaba/open-code-review) and review prompts from both that project and [PR-Agent](https://github.com/The-PR-Agent/pr-agent). The skill selects rules for the files that changed. You can use it without installing either upstream tool.

The [coverage checker](references/workflow/report-format.md) compares the report with the review plan, checks quoted code against the source and combines findings across groups. It flags missing evidence and shows which files the reviewer skipped.

[Try a review](#use) · [Browse the rules](#whats-inside) · [Check the sources](references/source-provenance.md)

## Install

Claude Code and Codex can share one copy of the skill. Linking both agents to one folder saves space and keeps their copies in sync. The `DEVSKILLS` environment variable stores the path to that folder. If you already have a shared skills folder, use its path throughout.

Cloning requires [Git](https://git-scm.com/downloads). The optional installer and linker require Python 3.12 or later. Choose the installer or the manual steps for your platform. You can inspect the linked scripts before running them.

<details>
<summary>Windows (PowerShell)</summary>

These commands run in PowerShell. [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py) clones the skill, sets `DEVSKILLS` if needed and links the shared copy into `~/.claude/skills` and `~/.agents/skills`.

Download the installer into your current folder.

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py" -OutFile install_skill.py
```

Install and link the skill. Omit `--apply` to preview the plan. Open a new terminal after installation.

```powershell
python install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root "D:\dev\SKILLS" --apply
```

**Manual setup**

If you used the installer, setup is complete. Otherwise, save the shared folder path for future PowerShell sessions.

```powershell
setx DEVSKILLS "D:\dev\SKILLS"
```

Set the same path in this session.

```powershell
$env:DEVSKILLS = "D:\dev\SKILLS"
```

Create the parent folder if needed.

```powershell
New-Item -ItemType Directory -Force -Path "D:\dev"
```

Create the shared skills folder.

```powershell
New-Item -ItemType Directory -Force -Path $env:DEVSKILLS
```

Clone the repository into a folder that matches the skill name.

```powershell
git clone https://github.com/LevyBytes/code-review-cauldron "$env:DEVSKILLS\code-review-cauldron"
```

**Link the skill**

You can use [`link_skills.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/link_skills.py) or create the links manually. For the script option, clone its repository if you do not already have it.

```powershell
git clone https://github.com/LevyBytes/AI-skill-drafting "$env:DEVSKILLS\skill-drafting"
```

Link only Code Review Cauldron into both agents’ personal skills folders. Without `--skill`, the helper selects every skill in the shared folder.

```powershell
python "$env:DEVSKILLS\skill-drafting\scripts\link_skills.py" --skill code-review-cauldron --apply
```

Alternatively, the following four commands create the links by hand. Start by creating the Claude Code skills folder.

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills"
```

Create a directory junction to the shared copy for Claude Code.

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\code-review-cauldron" -Target "$env:DEVSKILLS\code-review-cauldron"
```

Create the Codex skills folder.

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.agents\skills"
```

Link Codex to the same copy.

```powershell
New-Item -ItemType Junction -Path "$HOME\.agents\skills\code-review-cauldron" -Target "$env:DEVSKILLS\code-review-cauldron"
```

</details>

<details>
<summary>Linux (Bash)</summary>

These commands run in Bash. [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py) clones the skill, sets `DEVSKILLS` if needed and links the shared copy into `~/.claude/skills` and `~/.agents/skills`.

Download the installer into your current folder.

```sh
curl -fsSLO https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py
```

Install and link the skill. Omit `--apply` to preview the plan. Open a new terminal after installation.

```sh
python3 install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root ~/dev/SKILLS --apply
```

**Manual setup**

If you used the installer, setup is complete. Otherwise, save the shared folder path for future interactive Bash sessions. Add this line only once.

```sh
echo 'export DEVSKILLS="$HOME/dev/SKILLS"' >> ~/.bashrc
```

Set the same path in this session.

```sh
export DEVSKILLS="$HOME/dev/SKILLS"
```

Create the parent folder if needed.

```sh
mkdir -p ~/dev
```

Create the shared skills folder.

```sh
mkdir -p "$DEVSKILLS"
```

Clone the repository into a folder that matches the skill name.

```sh
git clone https://github.com/LevyBytes/code-review-cauldron "$DEVSKILLS/code-review-cauldron"
```

**Link the skill**

You can use [`link_skills.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/link_skills.py) or create the links manually. For the script option, clone its repository if you do not already have it.

```sh
git clone https://github.com/LevyBytes/AI-skill-drafting "$DEVSKILLS/skill-drafting"
```

Link only Code Review Cauldron into both agents’ personal skills folders. Without `--skill`, the helper selects every skill in the shared folder.

```sh
python3 "$DEVSKILLS/skill-drafting/scripts/link_skills.py" --skill code-review-cauldron --apply
```

Alternatively, the following four commands create the links by hand. Start by creating the Claude Code skills folder.

```sh
mkdir -p ~/.claude/skills
```

Create a symbolic link to the shared copy for Claude Code.

```sh
ln -s "$DEVSKILLS/code-review-cauldron" ~/.claude/skills/code-review-cauldron
```

Create the Codex skills folder.

```sh
mkdir -p ~/.agents/skills
```

Link Codex to the same copy.

```sh
ln -s "$DEVSKILLS/code-review-cauldron" ~/.agents/skills/code-review-cauldron
```

</details>

## Use

You can invoke the skill with `/code-review-cauldron` in Claude Code or `$code-review-cauldron` in Codex. Give the agent a diff or name the files you want reviewed.

> Review this diff without changing any files. For each finding, cite the file and line, explain what triggers the problem and show how the behavior changes. List anything you could not check.

For a focused review, try one of these questions.

| Question | Reference |
| --- | --- |
| Could two calls to this Python function share a mutable default? | [Python rules](references/application-languages/python.md) |
| Does this Terraform change expose SSH to the public internet? | [Terraform rules](references/infrastructure-and-ci/terraform.md) |
| Which findings still hold after checking the surrounding code? | [Checking findings](references/workflow/running-the-review.md) |
| How should I describe the change and its risks in a pull request? | [Review reports and PR descriptions](references/workflow/report-format.md) |

[Preparing a review](references/workflow/preparing-a-review.md) covers workspace changes, branch comparisons, individual commits and entire folders. The local commands require Python 3.12 or later. Change reviews also require Git. The same commands run as tools of a [Model Context Protocol server](references/workflow/mcp-server.md) over stdio.

## What's inside

| Area | Pages | Covers |
| --- | --- | --- |
| Workflow | 8 | [Preparing a review](references/workflow/preparing-a-review.md), [running the review](references/workflow/running-the-review.md), [protocol knowledge](references/workflow/protocol-knowledge.md), [the MCP server](references/workflow/mcp-server.md), [following up on earlier findings](references/workflow/following-up.md), [the report and PR descriptions](references/workflow/report-format.md), [other tasks](references/workflow/other-tasks.md), [adding rule sets](references/workflow/adding-rule-sets.md) |
| [Review method](references/review-method/INDEX.md) | 7 | State chains, interleavings, callers and tests, tracing a file, bug, security and performance lanes, verifying findings, writing findings and pending items |
| [Cross-cutting checks](references/cross-cutting-checks/INDEX.md) | 7 | Change shape, async and concurrency, access control, untrusted input, secrets and cryptography, React and interface, state and data integrity |
| [Language traps](references/language-traps/INDEX.md) | 5 | Python, JavaScript and TypeScript, Go, Java and Ruby code that looks right and is not |
| [Open Code Review guidance](references/open-code-review-guidance/INDEX.md) | 16 | Its file review, planning, grouping, finding filter, line location, behavior and context compression prompts, scan template, tool definitions and delegation steps |
| [Open Code Review agent prompts](references/open-code-review-agents/INDEX.md) | 9 | Its agent skills, slash commands, QCA system prompt and connection test |
| [Open Code Review rule layers](references/open-code-review-rule-layers/INDEX.md) | 9 | How project and user rule files layer, merge, filter and resolve, with recipes |
| [PR-Agent guidance](references/pr-agent-guidance/INDEX.md) | 22 | Its reviewer and description prompts, diff format, reviewer and tool settings, context instructions and compliance checklist |
| [PR-Agent task prompts](references/pr-agent-tools/INDEX.md) | 13 | Its prompts for questions, line questions, changelogs, documentation, labels and help |
| [Application languages](references/application-languages/INDEX.md) | 9 | Python, JavaScript and TypeScript, Java, Kotlin, C#, Go, Ruby, PHP |
| [Mobile languages](references/mobile-languages/INDEX.md) | 5 | Swift and SwiftUI, Objective-C, ArkTS |
| [Functional languages](references/functional-languages/INDEX.md) | 7 | Scala, Clojure, F#, Elm, Haskell, OCaml and ReasonML |
| [Scientific languages](references/scientific-languages/INDEX.md) | 4 | Julia, R, MATLAB |
| [Systems languages](references/systems-languages/INDEX.md) | 7 | C, C++, Rust, Zig, Nim, CUDA and HIP, shaders |
| [Web templates](references/web-templates/INDEX.md) | 8 | Jinja, ERB, EJS, Liquid, Nunjucks, Handlebars, Mustache, Pug, Haml, Slim, FreeMarker, Astro |
| [Data and schemas](references/data-and-schemas/INDEX.md) | 9 | SQL, MyBatis mappers, Prisma, GraphQL, Protocol Buffers, Thrift, Cap'n Proto, JSON, YAML |
| [Build manifests](references/build-manifests/INDEX.md) | 8 | `package.json`, `pom.xml`, `build.gradle`, `Cargo.toml`, `composer.json`, Starlark and Bazel |
| [Infrastructure and CI](references/infrastructure-and-ci/INDEX.md) | 8 | GitHub Actions and repository configuration, Terraform, Bicep, Nix, Dhall, Jsonnet, Rego |
| [Shell scripting](references/shell-scripting/INDEX.md) | 5 | PowerShell, Nushell |
| [Smart contracts](references/smart-contracts/INDEX.md) | 4 | Solidity, Vyper, Move and `Move.toml` |
| [Localization](references/localization/INDEX.md) | 3 | gettext `.po` catalogs and `.pot` templates, Java `.properties` files |
| Hardware description | 2 | [Verilog and SystemVerilog](references/hardware-description/verilog.md), [VHDL](references/hardware-description/vhdl.md) |
| [General checks](references/general-checks.md) | 1 | Files no rule page covers |

| File or folder | Contents |
| --- | --- |
| `scripts/review_plan.py` | Groups files and selects review rules. Secret exclusions match known paths only. Credentials in other files can still be read. Add each additional credential path with `--exclude` before planning. |
| `scripts/review_coverage.py` | Validates file coverage and evidence, reconciles findings and returns a report with local history. Supply `--repo` for version 2 plans. |
| `scripts/mcp_server.py` | Offers the planner, protocol scan, documentation tools and coverage check as MCP 2026-07-28 tools over stdio, with the Python standard library only. |
| `scripts/api_contracts.py` | Lists the external calls a change makes, splits saved documentation into sections and checks that each call's verdict cites a section of a page about it. |
| `scripts/prior_findings.py` | Reads a pull request's review threads with read-only GitHub queries, places each finding's lines with `git blame` and `git diff`, and checks the report's verdict on each. |
| `scripts/protocol_scan.py` | Finds the protocols and platform APIs a planned change talks to and proposes the official specifications to fetch into the shared research store. Uses no network. |
| `assets/protocol-signals.json` | Detection signals and official sources for 16 protocols and platform APIs. |
| `assets/rule-map.json` | 70 path rules that pick the rule pages for a file, including the first-line test that tells Objective-C `.m` files from MATLAB. |
| `assets/review-exclusions.json` | Secret paths, 136 exclusion patterns in five groups, and 156 reviewable file extensions. |
| `assets/licenses/` | The MIT License text that PR-Agent's material requires. |
| `evals/` | Nine activation cases and nine task cases. [Evaluation instructions](evals/EVALS.md) explain how to score them. Model evaluations have not been run. |

## When agents load this skill

Use when reviewing code changes, pull requests, commits, branch comparisons or whole folders for defects: picking files with read-only Git, matching each file to its language or format rule pages, planning and grouping the review, judging what to flag, tracing behavior changes, and writing a findings report with coverage, a pull request description or a compliance check; also for answering questions about a change and drafting its changelog, docs or labels. Rule pages copy Open Code Review's rules word for word for application, mobile, functional, scientific and systems languages, GPU kernels and shaders, web templates, SQL and schemas, build manifests, infrastructure and CI, shell scripts, smart contracts, hardware description languages and localization files, and the method follows Open Code Review's and PR-Agent's copied prompts plus adapted tracing, fact-checking and cross-language checks. Not for running linters or test suites, fixing code without a review, or security testing of live systems.

## The work behind the references

Longer documents are split at section headings, so 70 source documents yield 79 language and format pages plus [general checks](references/general-checks.md). Five guidance collections preserve the upstream prompts, settings and review procedures. The workflow pages explain how to apply them locally. The review method, cross-cutting checks and language traps restate principles from other open source reviewers and from confirmed bot findings in this skill's own words.

[Source provenance](references/source-provenance.md) records the exact revisions, licenses and formatting changes. [NOTICE](NOTICE) credits both projects. Code Review Cauldron is independent of both upstream projects.

## Contributing

Anyone can [open an issue](https://github.com/LevyBytes/code-review-cauldron/issues/new) to suggest a check, improve a prompt or point out a false alarm. A small example is enough to start. What did the reviewer miss, and when would the same code be safe?

For example, a Python function that appends to a default list can leak one caller’s data into the next call. A useful review rule explains how to spot the mutation and why a fresh list created inside the function avoids the problem. See the [Python rules](references/application-languages/python.md) for the existing check.

If you know which page should change, link it and the relevant documentation. The maintainer reviews your issue and GitHub account and replies in the issue. Once approved, you can open a pull request that links back to the issue. New maintainers follow the same approval process.

See the [contribution guide](.github/CONTRIBUTING.md). Please report vulnerabilities privately through the [security policy](SECURITY.md).

## Sources and license

Skill reference documentation is interpreted content for use in open source projects. Check against [official documentation sources](https://github.com/alibaba/open-code-review) when dealing with defects or issues that may come up from interpreting this skill's references.

Licensed under **Apache-2.0**; see [LICENSE](LICENSE). Part of the [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library.
