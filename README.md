<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:121216,50:FF5A3C,100:7C3AED&height=180&section=header&text=re-apk-audit&fontSize=64&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Reverse%20Engineering%20%C2%B7%20APK%20Build%20%C2%B7%20GitHub%20Emulator%20%C2%B7%20Screenshot%20Audit&descAlignY=58&descSize=16" width="100%"/>

<a href="https://github.com/alamin-sarkar-diganto/re-apk-audit-skill">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2600&pause=900&color=FF5A3C&center=true&vCenter=true&width=720&lines=Inspect+the+reference+APK;Rebuild+it+99%25+feature-for-feature;Clean+%C2%B7+Minimal+%C2%B7+Professional+UI;Prove+it+with+emulator+screenshots" alt="Typing SVG"/>
</a>

</div>

<div align="center">

# re-apk-audit

### Reverse Engineering · APK Build · GitHub Emulator · Screenshot Audit

**One merged agent skill that takes a reference APK, inspects it, rebuilds it
feature-for-feature with original code and assets, and proves every step with
real emulator screenshots.**

[![Skill](https://img.shields.io/badge/agent-skill-FF5A3C?style=flat-square)](#)
[![Platform](https://img.shields.io/badge/platform-Android-3DDC84?style=flat-square&logo=android&logoColor=white)](#)
[![CI](https://img.shields.io/badge/test-GitHub%20Actions%20Emulator-2088FF?style=flat-square&logo=githubactions&logoColor=white)](#)
[![UI](https://img.shields.io/badge/UI-clean%20%C2%B7%20minimal%20%C2%B7%20professional-121216?style=flat-square)](#)
[![Match](https://img.shields.io/badge/feature%20copy-99%25-FF5A3C?style=flat-square)](#)
[![Ads](https://img.shields.io/badge/ads-none-22c55e?style=flat-square)](#)
[![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](#)

</div>

---

## Overview

<div align="center">

<img src="https://github-readme-stats.vercel.app/api/pin/?username=alamin-sarkar-diganto&repo=re-apk-audit-skill&theme=tokyonight&hide_border=true&bg_color=121216&title_color=FF5A3C&icon_color=FF5A3C&text_color=c9d1d9" alt="Repo card"/>

</div>


`re-apk-audit` is a single, self-contained workflow for AI agents that need to
understand an existing Android app and ship a clean-room rebuild of it —
without a local emulator, without a physical device, and without paid
services.

The pipeline was proven end-to-end on a real project: a 30 MB reference
editor APK was inspected, rebuilt as an original app, and verified on a
GitHub-hosted Android emulator with screenshot evidence at every step.

## Pipeline

```mermaid
flowchart LR
    A[Reference APK] --> B[RE Inspection]
    B --> C[99% Match Report]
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

## Features

- **Reverse engineering inspection** — manifest, permissions, tech stack,
  screen/feature inventory, and a match-feasibility report *before* any
  code is written.
- **99% feature-copy target** — every feature, panel, tool order, and UX
  flow of the reference, verified panel by panel. The remaining 1% is
  original code, original generated icons/assets, original name, no ads.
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
- **Robolectric layer** — fast JVM UI/logic tests with native-graphics
  screenshots for daily iteration.
- **Replies in the user's language** — instructions are written in English,
  conversation follows the user.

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

## Repository Layout

```text
re-apk-audit-skill/
├── SKILL.md                 # Full agent instructions (the skill)
├── references/
│   └── commands.md          # Command snippets for every phase
└── README.md                # This file
```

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

## Contribution Snake

<div align="center">

<img src="https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/output/snake.svg" alt="Contribution snake animation" width="100%"/>

</div>

## License

MIT — use it, fork it, improve it.

<div align="center">

Built with care · Clean UI · Honest limits · Screenshot proof

</div>

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,50:FF5A3C,100:121216&height=120&section=footer&animation=fadeIn" width="100%"/>

</div>
