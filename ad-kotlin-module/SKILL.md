---
name: ad-kotlin-module
description: >-
  Use this skill when creating or refactoring Kotlin Android modules under this repo’s conventions—adding a new feature module, introducing a Kotlin library, adjusting module layout / Gradle / package structure, or whenever the user mentions a Kotlin module.
---

# Kotlin module rules

> Shared across agents. Canonical path: `C:\Users\Alpha\.agents\skills\ad-kotlin-module\SKILL.md`.
> `~\.cursor\skills\ad-kotlin-module` and `~\.workbuddy\skills\ad-kotlin-module` are junctions to it — edit the canonical copy only.

typically, for a kotlin feature module, should have two sub-modules, one android module(not required, based on your need), one domain module(not required, based on your need)
for example, feature-about-help-android, feature-about-help-domain
we follow MVVM architecture and clean architecture

## android module architecture

┌─────────────────────────────┐
│         UI Layer            │
│  Screen → ViewModel         │
│              │              │
│              ▼              │
│        Feature Config       │
└──────────────┬──────────────┘
               │ depends on
               ▼
┌─────────────────────────────┐
│       Domain Module         │
│         UseCase             │
└─────────────────────────────┘

Rule: UI → Domain only. Domain never depends on UI.
typically, file hierarchy will follow below pattern:
ui -> ui components
    compose -> all compose components
    other activity files
viewmodel
    androidmodel -> all android related models
    viewmodel -> where we put our viewmodels'
Utils -> other helper functions
XXXFeature.kt -> our feature file

the directory name is a reference, you need to consider based on the current module structure, respect the current structure.

### Layout check (required after add/move)

After adding or moving `.kt` under a feature android module, run and fix failures before continuing (cwd = target repo root):

```bash
python ~/.agents/skills/ad-kotlin-module/scripts/check_android_layout.py --git
python ~/.agents/skills/ad-kotlin-module/scripts/check_android_layout.py --module feature-<name>/android
```

Exit 0 = pass; non-zero = fix paths per hints.

### UI layer Rule

For compose UI Wrting conventions, refer to ad-kotlin-compose-ui skill

### viewModel Rule

for viewmodel writing conventions, refer to ad-kotlin-viewmodel skill

### XXXFeature.kt rule

- for XXXConfig, only add attributes which get from other modules or you need to use application context
