---
name: ad-kotlin-compose-ui
description: >-
  Guides Kotlin Jetpack Compose UI coding conventions for layout, theming,
  state, recomposition, and component structure. Use when writing or reviewing
  Compose UI, @Composable functions, Material/Compose screens, or when the user
  mentions Compose style, UI standards, or Kotlin UI conventions.
---

# Kotlin Compose UI Conventions

- when walking through the design, we need to analyze how the layout is orgnized first, use an efficient way to draw the layout.

- keep in mind the common component mindset, e.g. if we implement toolbar or dialog, for app consistency, we need to use common component here.
if there is no existing common component, tell the user to decide if we should build one or just create one for target module.

- **for UI components, never get informastion directly from XXXFeature, always use viewModel as a middleware.**

- For icons, download similar icons from google fonts, download svg file with library prefix. 

- when implementing some images, please tell open design to export the corresponding **svg** file instead of png and copy to target library resource directory with library prefix, if open design mcp cannot support export svg, let the user know and export mannually.
For sizes, use dp and sp correspondingly (xhdpi 2x). never use pixel

- **dont put all compose screens in one file to make it too long**, it is recommended to separate screens or components into independent file.

- when implementing one component, firstly we need to **search the official docs** whether there is a ready-to-use component instead of customizing one by ourself.

- if we need to implement a button group, the button group should be an independent compose function

- use colors in theme.

- get viewModel from UI using : val viewModel: ListenTrainingViewModel = viewModel { ListenTrainingViewModel() }

- dont use any hard-coded size value, always use dp/sp, never px

- never change the device density, except the AndroidAutoSize we already used in code.

- use edge-to-edge screen.