# Code Review Cauldron Agent Skill

![Code Review Cauldron](assets/crcauldron.svg)

Code review rules, prompts and lessons from real bugs, structured as 177 reference pages for AI coding agents. Scripts will be added as they are developed or contributed.

## Scope

This skill covers reviews of code changes, pull requests, commits, branch comparisons and whole folders: matching each file to its language or format rules, tracing behavior changes, checking findings and reporting them with coverage. It also covers questions about a change and its pull request description, changelog, documentation and labels.

## Skill Contents

| Area | Pages | Covers |
| --- | ---: | --- |
| Workflow | 8 | [Preparing a review](references/workflow/preparing-a-review.md), [running the review](references/workflow/running-the-review.md), [protocol knowledge](references/workflow/protocol-knowledge.md), [the MCP server](references/workflow/mcp-server.md), [following up on earlier findings](references/workflow/following-up.md), [the report and PR descriptions](references/workflow/report-format.md), [other tasks](references/workflow/other-tasks.md), [adding rule sets](references/workflow/adding-rule-sets.md) |
| [Review method](references/review-method/INDEX.md) | 7 | State chains, interleavings, callers and tests, tracing a file, bug, security and performance lanes, verifying findings, writing findings and pending items |
| [Cross-cutting checks](references/cross-cutting-checks/INDEX.md) | 7 | Change shape, async and concurrency, access control, untrusted input, secrets and cryptography, React and interface, state and data integrity |
| [Language traps](references/language-traps/INDEX.md) | 5 | Python, JavaScript and TypeScript, Go, Java and Ruby code that looks right and hides a bug |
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
| [General checks](references/general-checks.md) | 1 | Files outside the language and format rules |

| File or folder | What it does or holds |
| --- | --- |
| `scripts/review_plan.py` | Groups files and selects review rules. It leaves out known secret paths, and `--exclude` adds any other path that holds credentials. |
| `scripts/review_coverage.py` | Compares the report with the review plan, checks quoted code against the source, combines findings across groups and lists the files a reviewer skipped. Version 2 plans take `--repo`. |
| `scripts/mcp_server.py` | Offers the planner, protocol scan, documentation tools and coverage check as MCP 2026-07-28 tools over stdio. |
| `scripts/api_contracts.py` | Lists the external calls a change makes, splits saved documentation into sections and checks that each call's verdict cites a section of a page about it. |
| `scripts/prior_findings.py` | Reads a pull request's review threads with read-only GitHub queries, places each finding's lines with `git blame` and `git diff`, and checks the report's verdict on each. |
| `scripts/protocol_scan.py` | Finds the protocols and platform APIs a planned change talks to and proposes the official specifications to fetch into the shared research store. It works offline. |
| `assets/protocol-signals.json` | Detection signals and official sources for 16 protocols and platform APIs. |
| `assets/rule-map.json` | 70 path rules that pick the rule pages for a file, including the first-line test that tells Objective-C `.m` files from MATLAB. |
| `assets/review-exclusions.json` | Secret paths, 136 exclusion patterns in five groups, and 156 reviewable file extensions. |
| `assets/licenses/` | The MIT License text that PR-Agent's material requires. |
| `evals/` | Nine activation cases and nine task cases. [Evaluation instructions](evals/EVALS.md) explain how to score them. |

The 70 rule documents of Open Code Review are split at their section headings into 79 language and format pages and the general checks. The scripts run on Python 3.12 or later with its standard library, and change reviews also need Git.

## Example Queries

- "Review this diff. For each finding, cite the file and line, what triggers the problem and how the behavior changes."
- "Could two calls to this Python function share a mutable default?"
- "Does this Terraform change expose SSH to the public internet?"
- "Which findings still hold after checking the surrounding code?"
- "How should I describe this change and its risks in a pull request?"

The skill loads automatically when a request matches its scope. It can also be called by name: `/code-review-cauldron` in Claude Code, `$code-review-cauldron` in Codex.

## Installation

### Installation with npx

**Requirements:** [Node.js](https://nodejs.org/en/download) 22.20 or later, and [Git](https://git-scm.com/downloads).

```sh
npx skills add LevyBytes/code-review-cauldron
```

The [skills CLI](https://github.com/vercel-labs/skills) prompts for the agents and for project or account installation. It sends anonymous usage data to [skills.sh](https://www.skills.sh/). Set `DISABLE_TELEMETRY=1` to disable this.

### Shared Installation

One copy of the skill is stored in a central folder and linked into each agent's skills folder, so all agents and projects use the same copy.

Links also enable and disable skills on demand, so context is optimized for each task. Agents load the name and description of every linked skill into context; linking the skills a task needs keeps that context focused.

- **Enable:** link the skill into an agent's skills folder. In Claude Code and Codex, a link in a project's `.claude/skills` or `.agents/skills` folder enables it for that project.
- **Disable:** remove the link. The skill stays in the central folder, ready to be linked again.

The examples use `D:\SKILLS` on Windows and `~/SKILLS` on Linux, stored in the environment variable `$env:SKILLS` (`$SKILLS` on Linux). Any folder and variable name can be used.

A scripted installation is available from my [skill-drafting](https://github.com/LevyBytes/AI-skill-drafting) skill, which holds agent skills to a higher standard than the [Agent Skills specification](https://agentskills.io/specification) and links one copy to all your agents to save storage space and share improvements. One command saves the variable, creates the folders, clones the skill and links it into `~/.claude/skills` and `~/.agents/skills`. A second command links it for Google Antigravity. `--skills-root` sets the folder and `--variable` sets the variable name.

<details>
<summary>Windows directions - expand for commands</summary>

#### Scripted Installation

**Requirements:** Python 3.12 or later, and Git.

1. Download [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py):

   ```powershell
   Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py" -OutFile install_skill.py
   ```

2. Preview the plan:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root "D:\SKILLS" --variable SKILLS
   ```

3. Install the skill:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root "D:\SKILLS" --variable SKILLS --apply
   ```

4. Link the skill for Google Antigravity:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root "D:\SKILLS" --variable SKILLS --into "$HOME\.gemini\config\skills" --apply
   ```

5. Open a new terminal to load `SKILLS`.

#### Manual Installation

**Requirements:** Git.

1. Save `SKILLS` for the Windows account:

   ```powershell
   setx SKILLS "D:\SKILLS"
   ```

2. Set `SKILLS` in the current terminal:

   ```powershell
   $env:SKILLS = "D:\SKILLS"
   ```

3. Create the `SKILLS` folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path $env:SKILLS
   ```

4. Clone the skill:

   ```powershell
   git clone https://github.com/LevyBytes/code-review-cauldron "$env:SKILLS\code-review-cauldron"
   ```

5. Create the Claude Code skills folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills"
   ```

6. Link the skill for Claude Code:

   ```powershell
   New-Item -ItemType Junction -Path "$HOME\.claude\skills\code-review-cauldron" -Target "$env:SKILLS\code-review-cauldron"
   ```

7. Create the skills folder shared by the other agents:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.agents\skills"
   ```

8. Link the skill for the other agents:

   ```powershell
   New-Item -ItemType Junction -Path "$HOME\.agents\skills\code-review-cauldron" -Target "$env:SKILLS\code-review-cauldron"
   ```

9. Create the Google Antigravity skills folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.gemini\config\skills"
   ```

10. Link the skill for Google Antigravity:

    ```powershell
    New-Item -ItemType Junction -Path "$HOME\.gemini\config\skills\code-review-cauldron" -Target "$env:SKILLS\code-review-cauldron"
    ```

#### Enabling and Disabling the Skill

- Disable the skill in Claude Code:

  ```powershell
  (Get-Item "$HOME\.claude\skills\code-review-cauldron").Delete()
  ```

- Disable the skill in the other agents:

  ```powershell
  (Get-Item "$HOME\.agents\skills\code-review-cauldron").Delete()
  ```

- Disable the skill in Google Antigravity:

  ```powershell
  (Get-Item "$HOME\.gemini\config\skills\code-review-cauldron").Delete()
  ```

- Enable the skill again with the link commands in steps 6, 8 and 10 of Manual Installation.

</details>

<details>
<summary>Linux directions - expand for commands</summary>

#### Scripted Installation

**Requirements:** Python 3.12 or later, and Git.

1. Download [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py):

   ```sh
   curl -fsSLO https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py
   ```

2. Preview the plan:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root ~/SKILLS --variable SKILLS
   ```

3. Install the skill:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root ~/SKILLS --variable SKILLS --apply
   ```

4. Link the skill for Google Antigravity:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/code-review-cauldron --skills-root ~/SKILLS --variable SKILLS --into ~/.gemini/config/skills --apply
   ```

5. Open a new terminal to load `SKILLS`.

#### Manual Installation

**Requirements:** Git.

1. Save `SKILLS` in `~/.bashrc`:

   ```sh
   echo 'export SKILLS="$HOME/SKILLS"' >> ~/.bashrc
   ```

2. Set `SKILLS` in the current terminal:

   ```sh
   export SKILLS="$HOME/SKILLS"
   ```

3. Create the `SKILLS` folder:

   ```sh
   mkdir -p "$SKILLS"
   ```

4. Clone the skill:

   ```sh
   git clone https://github.com/LevyBytes/code-review-cauldron "$SKILLS/code-review-cauldron"
   ```

5. Create the Claude Code skills folder:

   ```sh
   mkdir -p ~/.claude/skills
   ```

6. Link the skill for Claude Code:

   ```sh
   ln -s "$SKILLS/code-review-cauldron" ~/.claude/skills/code-review-cauldron
   ```

7. Create the skills folder shared by the other agents:

   ```sh
   mkdir -p ~/.agents/skills
   ```

8. Link the skill for the other agents:

   ```sh
   ln -s "$SKILLS/code-review-cauldron" ~/.agents/skills/code-review-cauldron
   ```

9. Create the Google Antigravity skills folder:

   ```sh
   mkdir -p ~/.gemini/config/skills
   ```

10. Link the skill for Google Antigravity:

    ```sh
    ln -s "$SKILLS/code-review-cauldron" ~/.gemini/config/skills/code-review-cauldron
    ```

#### Enabling and Disabling the Skill

- Disable the skill in Claude Code:

  ```sh
  rm ~/.claude/skills/code-review-cauldron
  ```

- Disable the skill in the other agents:

  ```sh
  rm ~/.agents/skills/code-review-cauldron
  ```

- Disable the skill in Google Antigravity:

  ```sh
  rm ~/.gemini/config/skills/code-review-cauldron
  ```

- Enable the skill again with the link commands in steps 6, 8 and 10 of Manual Installation.

</details>

## Supported Agents

| Agent | Skills folder |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` |
| [Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills` |
| [Google Antigravity](https://antigravity.google/docs/skills) | `~/.gemini/config/skills` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.agents/skills` |
| [Grok Build](https://docs.grok.com/build/agents-window/skills) (formerly Cursor) | `~/.agents/skills` |
| [Pi](https://pi.dev/docs/latest/skills) | `~/.agents/skills` |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/HEAD/packages/skill/skill-filesystem/README.md) | `~/.agents/skills` |

## Skill Conformance

This skill meets the [Agent Skills specification](https://agentskills.io/specification), the open standard originally developed by Anthropic, and exceeds its format requirements.

## Contributing

This collection grows with each bug that slips through a review. A useful issue shows a small example, what the review missed and when the same code is safe.

Pull requests are accepted from approved contributors. Open an issue that describes the proposed change; the maintainer reviews the issue and the GitHub account before approval. See [CONTRIBUTING](.github/CONTRIBUTING.md). This is to deal with the unsolicited advertisements and bot spam that now permeate the GitHub community.

## Sources and License

The language and format rules and the review prompts are copied from [Open Code Review](https://github.com/alibaba/open-code-review) and [PR-Agent](https://github.com/The-PR-Agent/pr-agent). The review method, cross-cutting checks and language traps are written for this skill from the principles of other open source reviewers and confirmed review findings. [Source provenance](references/source-provenance.md) records the revisions and licenses. Report errors by opening an issue.

Material from Open Code Review is licensed under [Apache-2.0](LICENSE-APACHE), and material from PR-Agent under the [MIT License](assets/licenses/MIT-pr-agent.txt).

Code Review Cauldron Agent Skill is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
Copyright (c) 2026 David Levy (LevyBytes) and the Code Review Cauldron Agent Skill contributors. Required notices are in [NOTICE](NOTICE).

This skill is part of my [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library, which supports my [SAVMI](https://github.com/LevyBytes/agent-kaizen/blob/HEAD/docs/KAIZEN_SYSTEM.md) framework.
