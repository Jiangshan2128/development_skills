---
name: ad-kotlin-viewmodel
description: >-
  Guides Kotlin ViewModel coding conventions for state holders, UI state,
  side effects, coroutines, and lifecycle-aware data. Use when writing or
  reviewing ViewModels, StateFlow/SharedFlow usage, screen state modeling,
  or when the user mentions ViewModel style, MVVM, or ViewModel standards.
---

# Kotlin ViewModel Conventions

- **dont extends from AndroidViewModel**
- **dont get android resource from viewModel**, e.g. R.getString(), dont do that, pass an event back to UI layer, let UI layer to do the resource related action.
- **For state in viewModel, the state only contains the attributes which need to be updated or get from outside.**, think carefully when adding aattributes in uiState to see if it is nessecery.
- **viewModel should have a config property**, if viewModel wants to communicate with other modules, use config with lambda functions or properties to get it.
- **example: class AboutHelpViewModel(val config: AboutHelpAndroidConfig = AboutHelpAndroidFeature.config)**
- **viewModel should not contain any android components.**
- if viewModel need to use some string values which is not going to be displayed on UI, should define these values in companion object in viewModel, or independent XxxConstants.kt
- viewModel should not contain context, get the information through config, if this leads to too many lambdas only because of context in config(more than five), you can consider use the pattern below code block
- ```kotlin
  interface DeviceInfoReader {
  fun versionName(): String
  fun deviceSerial(): String
  }

  data class AboutHelpAndroidConfig(
  val deviceInfo: DeviceInfoReader,
  val openManual: () -> Unit,
  )
  ```
