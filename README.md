<div align="center">

<img src="assets/banner-neon.webp" width="100%" alt="re-apk-audit animated banner"/>

<a href="https://github.com/alamin-sarkar-diganto/re-apk-audit-skill">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2600&pause=900&color=FF5A3C&center=true&vCenter=true&width=720&lines=Inspect+the+reference+APK;Rebuild+it+feature-for-feature+%28target%29;Clean+%C2%B7+Minimal+%C2%B7+Professional+UI;Prove+it+with+emulator+screenshots" alt="Typing SVG"/>
</a>

</div>

<div align="center">

# re-apk-audit

### Reverse Engineering · APK Build · GitHub Emulator · Screenshot Audit

**One merged agent skill with two entry routes: give it a reference APK and
it inspects and rebuilds it feature-for-feature with original code and
assets — or give it just an idea and it designs and builds a brand-new app
from scratch, no RE needed. Either way it proves every step with real
emulator screenshots.**

[![Skill](https://img.shields.io/badge/agent-skill-FF5A3C?style=flat-square)](#)
[![Platform](https://img.shields.io/badge/platform-Android-3DDC84?style=flat-square&logo=android&logoColor=white)](#)
[![CI](https://img.shields.io/badge/test-GitHub%20Actions%20Emulator-2088FF?style=flat-square&logo=githubactions&logoColor=white)](#)
[![UI](https://img.shields.io/badge/UI-clean%20%C2%B7%20minimal%20%C2%B7%20professional-121216?style=flat-square)](#)
[![Match](https://img.shields.io/badge/feature%20match-target%2C%20not%20a%20guarantee-FF5A3C?style=flat-square)](#)
[![Ads](https://img.shields.io/badge/ads-none-22c55e?style=flat-square)](#)
[![License](https://img.shields.io/badge/license-use--only%20(proprietary)-blue?style=flat-square)](#)
[![Stars](https://img.shields.io/github/stars/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=FF5A3C)](https://github.com/alamin-sarkar-diganto/re-apk-audit-skill/stargazers)
[![Forks](https://img.shields.io/github/forks/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=7C3AED)](https://github.com/alamin-sarkar-diganto/re-apk-audit-skill/forks)
[![Last commit](https://img.shields.io/github/last-commit/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=22c55e)](https://github.com/alamin-sarkar-diganto/re-apk-audit-skill/commits/main)
[![Issues](https://img.shields.io/github/issues/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=2088FF)](https://github.com/alamin-sarkar-diganto/re-apk-audit-skill/issues)

</div>

---

## Contents

- [Quick Start](#quick-start) · [Overview](#overview) · [Pipeline](#pipeline)
- [Proof, Not Promises](#proof-not-promises) · [Features](#features)
- [First-Time Setup](#first-time-setup) · [Examples](examples/) · [Troubleshooting](docs/troubleshooting.md)
- [Security](#security--handling-untrusted-apks) · [Tests & CI](#tests--ci)
- [Roadmap](#roadmap) · [FAQ](#faq) · [Star History](#star-history) · [License](#license)

---

## Quick Start

**In one line:** give your AI agent a reference APK (or just an app idea) —
it inspects, rebuilds with original code/assets, builds APK+AAB, and proves
the result with real emulator screenshots.

Install the skill into your agent's skills folder:

```bash
curl -fsSL https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/main/scripts/install.sh | bash
```

One command installs (or updates) the skill into `~/.muse/skills/re-apk-audit`
— set `SKILLS_DIR` for a different agent skills folder.

**Inspect before you run (recommended):** piping a remote script into
`bash` runs whatever the server sends. The safer equivalent — download,
read it, then run it:

```bash
curl -fsSL https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/main/scripts/install.sh -o install.sh
less install.sh        # read it first
bash install.sh
```

**Pin what you install:** the one-liner tracks `main`, which changes.
For a reproducible install, clone at a pinned commit/tag instead and
update deliberately:

```bash
REPO_REF=<tag-or-commit-you-reviewed> bash install.sh
# or manually:
git clone https://github.com/alamin-sarkar-diganto/re-apk-audit-skill.git ~/.muse/skills/re-apk-audit
git -C ~/.muse/skills/re-apk-audit checkout <commit-or-tag-you-reviewed>
```

Manual alternative: `git clone` this repo into your skills directory.

Then just talk to your agent:

```text
Route A: "Here is a reference APK. Inspect it, tell me what can and
          cannot match, then rebuild it feature-for-feature."
Route B: "Build me a brand-new Android app: <your idea>. No reference APK."
```

Example output you get back at every step — not claims, evidence:

```text
Phase 1  RE inspection report   manifest · permissions · feature inventory · limits up front
Phase 3  Clean-room rebuild     original code/icons/assets, clean minimal UI, no ads
Phase 4  APK + AAB              kotlinc -> d8 -> aapt2 -> zipalign -> apksigner
Phase 5  Emulator proof         install -> launch -> tap every panel -> screenshot each one
Phase 6  Screenshot audit       reference vs rebuild, difference list, polish, re-proof
```

Proven on a real 30 MB reference editor: rebuilt as a **1.5 MB** original
app, emulator-verified in ~3.5 minutes. See [Proof, Not Promises](#proof-not-promises).

> ⭐ If this workflow saves you a device lab, a star helps other Android
> developers find it.


<img src="assets/wave.svg" width="100%"/>

## Overview

<div align="center">

<img src="https://github-readme-stats.vercel.app/api/pin/?username=alamin-sarkar-diganto&repo=re-apk-audit-skill&theme=tokyonight&hide_border=true&bg_color=121216&title_color=FF5A3C&icon_color=FF5A3C&text_color=c9d1d9" alt="Repo card"/>

</div>


`re-apk-audit` is a single workflow for AI agents that need to
understand an existing Android app and ship a clean-room rebuild of it,
or build a new Android app from a user's idea alone — without a local
emulator, without a physical device, and without paid services.

> **Where it runs:** inside the Muse agent's own Linux environment.
> The user only supplies the reference APK; RE, build, emulator test,
> and audit all happen agent-side, and the final APK+AAB are delivered
> back. The user/developer's OS (Windows, macOS, phone) does not matter
> and nothing is installed on their machine.
>
> **Prerequisites (not bundled in this repo):** the skill is the workflow
> document, not an installer. In the agent environment you need Android SDK
> build-tools, JDK 17, kotlinc, jadx, apktool, bundletool, a GitHub repo
> with an emulator-test Actions workflow (your device lab), and optionally
> Robolectric (experimental) for the fast local layer. Tool versions
> are pinned in `tools.lock`. All paths come from your own
> `config.env` (copy `templates/config.example.env`); see
> `references/setup.md` for installation and verification.

The pipeline was proven end-to-end on a real project: a 30 MB reference
editor APK was inspected, rebuilt as an original app, and verified on a
GitHub-hosted Android emulator with screenshot evidence at every step.

<img src="assets/wave.svg" width="100%"/>

## Pipeline

```mermaid
flowchart LR
    A[Reference APK] --> B[RE Inspection]
    B --> C[Match-Feasibility Report]
    C --> D[Clean-room Rebuild]
    D --> E[APK + AAB Build]
    E --> F[GitHub Emulator]
    F --> G[Screenshot Audit]
    G -->|difference found| D
    G -->|proof matches| H[Final Device Test]
    style A fill:#121216,stroke:#FF5A3C,color:#fff
    style D fill:#FF5A3C,stroke:#FF5A3C,color:#fff
    style F fill:#121216,stroke:#7C3AED,color:#fff
    style H fill:#22c55e,stroke:#22c55e,color:#fff
```


```text
Reference APK
    │
    ▼
┌─────────────────────┐   ┌─────────────────────┐   ┌─────────────────────┐
│ 1 · RE Inspection   │──▶│ 2 · Match Report    │──▶│ 3 · Clean-room      │
│ aapt · apktool      │   │ 99% feature target  │   │ rebuild (own code,  │
│ jadx · REA          │   │ limits stated first │   │ own icons/assets)   │
└─────────────────────┘   └─────────────────────┘   └──────────┬──────────┘
                                                               │
    ┌─────────────────────┐   ┌─────────────────────┐          ▼
    │ 6 · Final Test      │◀──│ 5 · Screenshot      │◀──┌─────────────────────┐
    │ work profile /      │   │ Audit (side-by-side │   │ 4 · APK + AAB Build │
    │ real device         │   │ diff → polish →     │   │ kotlinc → d8 →      │
    │                     │   │ re-run → proof)     │   │ aapt2 → sign        │
    └─────────────────────┘   └─────────────────────┘   └──────────┬──────────┘
                                                               │
                                                    ┌──────────▼──────────┐
                                                    │ GitHub Actions      │
                                                    │ Emulator (KVM)      │
                                                    │ install · launch ·  │
                                                    │ tap · screenshot    │
                                                    └─────────────────────┘
```

<img src="assets/wave.svg" width="100%"/>

<img src="assets/banner-minimal.webp" width="100%" alt="Feature-match target banner"/>

## Proof, Not Promises

<div align="center">

<img src="assets/demo.gif" width="420" alt="Animated demo: reference app panels and rebuild"/>

*Animated walkthrough — reference panels, then the skill-built rebuild.*

</div>


<table>
<tr>
<td align="center" width="50%">

**Reference app — reverse engineered**

<img src="assets/reference-pixellab.png" width="300" alt="Reference app running on GitHub emulator"/>

PixelLab 2.2.3, inspected with REA / apktool / jadx and run on the
GitHub emulator panel by panel. This is the app that was
**reverse engineered** — for feature and workflow understanding only.

</td>
<td align="center" width="50%">

**Rebuild — made with this skill**

<img src="assets/posterlab-v12.png" width="300" alt="PosterLab v1.2 running on GitHub emulator"/>

PosterLab v1.2, built with the **re-apk-audit skill**: original code,
original drawn icons, no emoji in UI, no ads. Same workflow, clean
minimal professional layout, verified by screenshot audit.

</td>
</tr>
</table>

| Metric | Result |
|---|---|
| Reference APK inspected | 30 MB, native Java, 100+ fonts, 400+ stickers |
| Rebuild size | **1.5 MB** APK + AAB |
| Emulator test run | ~3.5 min, install → launch → screenshot proof |
| Feature target | **99% target** — panels, tools, workflow (a target to verify panel-by-panel, not a guarantee) |
| Ads / billing | None — everything unlocked |

<img src="assets/wave.svg" width="100%"/>

## Features

- **Reverse engineering inspection** — manifest, permissions, tech stack,
  screen/feature inventory, and a match-feasibility report *before* any
  code is written.
- **99% feature-match target** — the goal is every feature, panel, tool
  order, and UX flow of the reference, verified panel by panel. It is a
  target, not a guarantee: what cannot match (server features, branded
  assets, big-game graphics) is stated up front in the Phase 1 report.
  The remainder is always original code, original generated
  icons/assets, original name, no ads.
- **Clean, minimal, professional UI** — generous spacing, no clutter,
  user-friendly navigation. **No emoji in the app UI**; icons only, and
  always self-generated/drawn icons.
- **APK + AAB builds without Gradle** — direct `kotlinc → d8 → aapt2 →
  zipalign → apksigner` pipeline, plus `bundletool` for AAB.
- **GitHub Actions emulator testing** — KVM-accelerated Android emulator in
  CI; scripted taps walk through every feature panel with a screenshot per
  panel.
- **Screenshot audit loop** — reference app and rebuild run side by side;
  concrete difference list, polish, re-run, proof.
- **Robolectric layer (experimental)** — optional fast JVM UI/logic
  tests with native-graphics screenshots for daily iteration. Guidance
  only, not bundled/tested; emulator proof is the gate (see SKILL.md
  Phase 4 for the minimal setup).
- **Replies in the user's language** — instructions are written in English,
  conversation follows the user.

<img src="assets/wave.svg" width="100%"/>

## First-Time Setup

1. **Connect GitHub.** The agent asks the user to log in / connect their
   GitHub account through a secure flow (never a token pasted in chat) so
   it can create and use a test-lab repo.
2. **Choose public or private repo** — the agent explains the trade-off
   and asks before creating anything:

   | | Public repo | Private repo |
   |---|---|---|
   | GitHub Actions minutes | **Unlimited / free** | 2,000 free min/month |
   | Emulator tests | No limit | ~500 runs/month (~4 min each) |
   | Visibility | Code & APKs visible to everyone | Hidden |

   > Reference APKs from other developers belong in a **private** repo.

3. **Design first.** The agent generates a UI design, shows it, builds to
   it, and proves the result with a real emulator screenshot. A generated
   mockup is direction only — the screenshot is the proof.

<img src="assets/wave.svg" width="100%"/>

## Why Developers Star This

- **It closes the loop.** Most agent workflows stop at "code written".
  This one ends with a screenshot of the app actually running.
- **It respects the reference.** Clean-room rebuild, original assets,
  honest limits stated before the first line of code.
- **It runs anywhere.** No local emulator, no KVM, no Docker, no paid
  device lab — GitHub Actions is the device lab.
- **It scales down to a phone.** Designed for developers who build on
  AndroidIDE with no PC, and still want professional verification.

<img src="assets/wave.svg" width="100%"/>

## Scripts

Real runnable helpers, not just instructions:

```bash
python3 scripts/inspect_apk.py app.apk          # Phase 1 report in one command
python3 scripts/inspect_apk.py app.apk --json   # machine-readable (docs/json-schema.md)
python3 scripts/diff_score.py ref.png new.png --diff-out diff.png   # Phase 6 score /100
# Aspect-ratio mismatch fails by default; --allow-resize only when understood.
# --min-score <n> gates CI (exit 1 below, 2 on error).
```

`inspect_apk.py` treats the APK as untrusted input: bounded processing
caps (oversized input is rejected, exit `2`, no partial JSON),
`schema_version` in `--json` output, `signing.verified` only `true`
when `apksigner verify` actually ran and succeeded (presence of
signing entries is not verification), unknown exported state reported
as `exported: null` + a warning instead of guessed, and duplicate zip
entries flagged. Schema: `docs/json-schema.md`.
Builds default to `TARGET_SDK=36`; tool versions are pinned in
`tools.lock`.

Plus hardening templates: `templates/emulator-matrix.yml` (API 26/34/36,
[guide](docs/multi-device-matrix.md)) and `templates/CrashHandler.kt`
(in-app crash log screen, [guide](docs/crash-handler.md)).

<img src="assets/wave.svg" width="100%"/>

## Examples & Troubleshooting

- **[Sample audit report](examples/sample-audit-report.md)** — a filled-in
  example of the evidence pack every run delivers (badging, signature,
  screenshot checklist, honest limits).
- **[Examples index](examples/README.md)** — sample prompts for both
  routes and what output to expect at each phase.
- **[Troubleshooting](docs/troubleshooting.md)** — emulator, signing,
  build-tools and Actions-minutes problems, with fixes.

<img src="assets/wave.svg" width="100%"/>

## Security — handling untrusted APKs

A reference APK is untrusted input: inspecting it means parsing hostile
data, and running it means executing someone else's code. The full
rules live in [SKILL.md](SKILL.md#untrusted-apk-handling-read-before-phase-1);
in short:

- Inspect in an **isolated workdir**, with **no secrets in the
  environment** (no tokens, keystore passwords, or API keys exported).
- **Never execute an unknown APK on the host** — emulator/device lab
  only, **network off** for untrusted references where possible.
- jadx/apktool parse attacker-controlled data: run them with a timeout
  on the pinned versions in `tools.lock`; a parser crash is a finding.
- Never blindly `unzip` a split bundle — check for path-traversal
  (`..`, absolute paths) and symlink entries first.
- Reference APKs and all artifacts (decompiled output, screenshots,
  `ui.xml`, logcat) go in a **private repo only**; **redact logcat**
  before uploading or sharing it anywhere else.

<img src="assets/wave.svg" width="100%"/>

## Tests & CI

[![CI](https://img.shields.io/badge/test-GitHub%20Actions%20Emulator-2088FF?style=flat-square&logo=githubactions&logoColor=white)](#tests--ci)

The emulator proof runs in **your** test-lab repo's GitHub Actions
(copy `templates/emulator-test.yml`, or `templates/emulator-matrix.yml`
for the API 26/34/36 matrix) — that is the CI this skill is built
around. The alive check is a gate: a dead process fails the job while
evidence artifacts still upload.

Quick local smoke checks for the bundled scripts (no emulator needed):

```bash
python3 scripts/inspect_apk.py --help
python3 scripts/inspect_apk.py app.apk --json   # schema: docs/json-schema.md
python3 scripts/diff_score.py ref.png new.png --min-score 90
bash -n scripts/install.sh templates/build-apk.sh
```

<img src="assets/wave.svg" width="100%"/>

## Roadmap

- [x] RE inspection + match-feasibility report
- [x] APK/AAB build without Gradle
- [x] GitHub emulator screenshot audit
- [x] Clean minimal professional UI rules
- [x] Multi-device emulator matrix (API 26 / 34 / 36)
- [x] Automated panel-by-panel diff scoring
- [x] Portable templates (config, build script, emulator workflow, reports)
- [x] One-command skill installer

<img src="assets/wave.svg" width="100%"/>

## FAQ

<details>
<summary><b>Does it copy the reference app?</b></summary>

No. Features and UX patterns are recreated with original code, icons,
fonts, and assets. Name and logo are always original.

</details>

<details>
<summary><b>Public or private test repo?</b></summary>

Public repos get unlimited free GitHub Actions minutes. Private repos get
2,000 free minutes/month on the free plan — roughly 500 emulator runs.
The skill asks before creating either.

</details>

<details>
<summary><b>Which language does the agent reply in?</b></summary>

The user's language. Instructions are written in English; conversation
follows the user.

</details>

<img src="assets/wave.svg" width="100%"/>

## Repository Layout

```text
re-apk-audit-skill/
├── SKILL.md                 # Full agent instructions (the skill)
├── references/
│   ├── commands.md          # Command snippets for every phase
│   └── setup.md             # Tool install + verification (agent Linux env)
├── templates/
│   ├── config.example.env   # Your paths/config template
│   ├── build-apk.sh         # Manual no-Gradle APK+AAB build
│   ├── emulator-test.yml    # GitHub Actions emulator workflow
│   ├── emulator-matrix.yml  # API 26/34/36 matrix workflow
│   ├── CrashHandler.kt      # In-app crash log screen template
│   ├── audit-report.md      # Delivery/audit report template
│   └── bug-report.md        # Bug report template
├── scripts/
│   ├── inspect_apk.py       # Phase 1 one-command APK inspection (--json/--md)
│   ├── diff_score.py        # Phase 6 screenshot similarity score + heatmap
│   └── install.sh           # One-command installer/updater
├── examples/                # Sample audit report + sample prompts
├── docs/
│   ├── troubleshooting.md   # Common problems and fixes
│   ├── multi-device-matrix.md  # API 26/34/36 emulator matrix guide
│   ├── crash-handler.md     # In-app crash log template guide
│   └── json-schema.md       # inspect_apk.py --json schema
├── assets/                  # README banners + proof screenshots/demo
├── .github/
│   ├── ISSUE_TEMPLATE/      # Bug report + feature request forms
│   ├── pull_request_template.md
│   └── workflows/snake.yml  # Contribution snake animation
├── tools.lock               # Pinned jadx/apktool/kotlinc/bundletool versions
├── CONTRIBUTING.md          # How to contribute
├── LICENSE                  # Use-only (proprietary)
└── README.md                # This file
```

<img src="assets/wave.svg" width="100%"/>

## Principles

- **Clean-room only.** Reference apps are inspected for feature
  understanding. Code, fonts, stickers, images, name, and logo are never
  copied.
- **Limits up front.** Anything that cannot reach the 99% target — server
  features, branded assets, AI-art effects — is stated before building,
  not discovered after.
- **Proof over claims.** Nothing is "done" until a real screenshot or test
  result shows it.
- **No paid services.** Free tiers only, end to end.

<img src="assets/wave.svg" width="100%"/>

## Contribution Snake

<div align="center">

<img src="https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/output/snake.svg" alt="Contribution snake animation" width="100%"/>

</div>

<img src="assets/wave.svg" width="100%"/>


<img src="assets/wave.svg" width="100%"/>

<div align="center">

<img src="https://github-readme-streak-stats.herokuapp.com/?user=alamin-sarkar-diganto&theme=tokyonight&hide_border=true&background=121216&ring=FF5A3C&fire=FF5A3C&currStreakLabel=FF5A3C" alt="GitHub streak"/>

<img src="https://github-readme-activity-graph.vercel.app/graph?username=alamin-sarkar-diganto&theme=tokyo-night&hide_border=true&bg_color=121216&color=FF5A3C&line=7C3AED&point=ffffff&area=true" width="100%" alt="Activity graph"/>

<img src="https://github-profile-trophy.vercel.app/?username=alamin-sarkar-diganto&theme=tokyonight&no-frame=true&no-bg=true&column=7" alt="Trophies"/>

</div>

<img src="assets/wave.svg" width="100%"/>

## Star History

<div align="center">

[![Star History Chart](https://api.star-history.com/svg?repos=alamin-sarkar-diganto/re-apk-audit-skill&type=Date)](https://star-history.com/#alamin-sarkar-diganto/re-apk-audit-skill&Date)

</div>

<img src="assets/wave.svg" width="100%"/>

## License

**Use-only (proprietary, source-available).** You may use this skill as-is, including for commercial work. You may not copy, modify, redistribute, or create derivative works from it without prior written permission. See [LICENSE](LICENSE).

<div align="center">

<img src="https://komarev.com/ghpvc/?username=alamin-sarkar-diganto&label=Profile%20views&color=FF5A3C&style=flat-square" alt="Profile views"/>
<img src="https://img.shields.io/github/stars/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=FF5A3C" alt="Stars"/>
<img src="https://img.shields.io/github/forks/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=7C3AED" alt="Forks"/>
<img src="https://img.shields.io/github/last-commit/alamin-sarkar-diganto/re-apk-audit-skill?style=flat-square&color=22c55e" alt="Last commit"/>

</div>

<div align="center">

Built with care · Clean UI · Honest limits · Screenshot proof

</div>

<div align="center">

<img src="assets/banner-3d.webp" width="100%" alt="Feature-match target animated banner"/>

</div>
