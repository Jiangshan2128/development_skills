# Unity arm64 IL2CPP — 参考

## Gradle / AGP

| Unity 导出常见 AGP | 推荐 Gradle |
|--------------------|-------------|
| 4.0.1（2021.3 常见） | 6.1.1 |

`gradle-wrapper.properties` 示例：

```properties
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\://mirrors.cloud.tencent.com/gradle/gradle-6.1.1-bin.zip
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
```

Android Studio：Gradle 选 **Gradle wrapper**，JDK 用 **8**（配合 AGP 4.0.1 / Unity 2021 工具链）。

## 模块与任务

| 工程类型 | 模块名 | `BuildIl2CppTask` |
|----------|--------|-------------------|
| Unity Export Project | `:unityLibrary` | 有 |
| 宿主裁剪模块（如 `flag_unityLibrary`） | `:flag_unityLibrary` | 通常无 |

正确命令：

```powershell
.\gradlew.bat :unityLibrary:BuildIl2CppTask
```

错误示例（任务不存在）：

```powershell
.\gradlew.bat :flag_unityLibrary:BuildIl2CppTask
```

## 常见错误

| 现象 | 原因 | 处理 |
|------|------|------|
| `BuildCompletionListener` | Gradle 8 + AGP 4.0.1 | 改用 Wrapper 6.1.1 |
| `BuildIl2CppTask not found` | 在宿主裁剪模块执行 | 换到完整导出工程 |
| Platform Tools `0.0` | Unity 读新 SDK 失败 | `sdk.dir` 改精简/配套 SDK，重启 Unity |
| 只有 main/unity 无 il2cpp | 未跑 IL2CPP 任务 | 执行 `BuildIl2CppTask` |
| debug 缓存里还有 `libmonobdwgc` / `armeabi-v7a` | 旧 Mono 构建残留 | 清 `build`，确认只保留 arm64 IL2CPP so |

## 导出目录关键结构

```
<export>/
  gradlew.bat
  gradle/wrapper/
  local.properties
  launcher/
  unityLibrary/
    build.gradle          # 含 BuildIl2CppTask
    src/main/
      jniLibs/arm64-v8a/  # libmain / libunity /（构建后）libil2cpp
      jniStaticLibs/arm64-v8a/baselib.a
      Il2CppOutputProject/
```

## 完整编 so 命令模板

```powershell
cd <export-root>
$env:JAVA_HOME = '<jdk8>'
$env:ANDROID_HOME = (Get-Content .\local.properties |
  Select-String '^sdk.dir=').ToString().Split('=',2)[1] -replace '\\\\','\' -replace '\\:',':'
.\gradlew.bat :unityLibrary:BuildIl2CppTask
Get-ChildItem .\unityLibrary\src\main\jniLibs\arm64-v8a\*.so
```
