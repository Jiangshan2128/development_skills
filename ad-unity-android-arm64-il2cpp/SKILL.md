---
name: ad-unity-android-arm64-il2cpp
description: >-
  将 Unity 工程导出为 Android Library，并用 Gradle 编译 arm64-v8a 原生库
 （libmain.so / libunity.so / libil2cpp.so）。在用户要求编译 Unity 64 位库、
  IL2CPP so、unityLibrary、BuildIl2CppTask，或同步 so 到 Android 宿主工程时使用。
  需要 Unity Hub / Editor 人工操作时必须暂停并给出步骤。
---

# Unity Android arm64 IL2CPP 库编译

## 目标产物

在 `unityLibrary/src/main/jniLibs/arm64-v8a/` 得到：

| 文件 | 来源 |
|------|------|
| `libmain.so` | Unity 导出自带 |
| `libunity.so` | Unity 导出自带 |
| `libil2cpp.so` | Gradle `BuildIl2CppTask` 生成（IL2CPP 必备） |

仅 `libmain` + `libunity`、没有 `libil2cpp` → 视为未完成。

## 进度清单

复制并勾选：

```
- [ ] 1. 确认路径与工具链
- [ ] 2. Unity Hub / Editor 导出 Android Library（用户操作，代理暂停）
- [ ] 3. 核对导出目录与 abiFilters arm64-v8a
- [ ] 4. 确保 Gradle Wrapper 6.1.x（匹配 AGP 4.0.1）
- [ ] 5. 配置 local.properties（sdk.dir / ndk.dir）
- [ ] 6. 执行 :unityLibrary:BuildIl2CppTask
- [ ] 7. 验证三个 .so
- [ ] 8. （可选）同步到宿主工程 jniLibs
```

## 默认本机路径（可被用户覆盖）

先问用户本次导出目录与宿主工程；未指定时可用：

| 项 | 默认 |
|----|------|
| Unity Editor | `E:/Unity/unitySetup/Unity 2021.3.6f1` |
| JDK 8 | `E:/aaa_Ada/unity/jdk8u302-b08` |
| NDK（与 Unity 配套） | `E:/aaa_Ada/unity/21.3.6528147` |
| 给 Unity 用的精简 SDK | `E:/yang_x/workSpace/AndroidPlayer/SDK` |
| 完整 Studio SDK（勿默认给旧 Unity 探测） | `E:/Android/Android_SDK` |
| 导出工程示例 | `E:/aaa_Ada/unityLibrary` |
| 宿主模块示例 | `.../flag_unityLibrary/src/main/jniLibs/arm64-v8a` |

环境变量：`JAVA_HOME` → JDK 8；`ANDROID_HOME` / `ANDROID_SDK_ROOT` → 本次 `sdk.dir`。

## Step 1 — 确认路径

1. 向用户确认：Unity 工程路径、导出目标目录、是否只要 arm64、是否要拷到宿主模块。
2. 检查 Editor / JDK / NDK / SDK 目录是否存在。
3. **不要**用过新的系统 Gradle 8 直接编 Unity 2021 导出工程。

## Step 2 — Unity 导出（必须暂停）

代理**不能**代替用户点 Unity Hub / Editor。到此**停止自动化**，用中文列出步骤，等用户回复「已导出」或给出导出目录后再继续。

告知用户（可按实际版本微调菜单名）：

1. 打开 **Unity Hub**，用已安装的 **2021.3.x**（或项目所需 LTS）打开工程。
2. `File` → `Build Settings` → Platform 选 **Android** → `Switch Platform`（若尚未切换）。
3. `Player Settings` 确认：
   - Scripting Backend = **IL2CPP**
   - Target Architectures **只勾 ARM64**（不要 ARMv7，除非用户明确要）
4. `Build Settings` 勾选 **Export Project**（导出 Gradle 工程，不是直接打 APK）。
5. 点击 **Export**，选空目录（例如 `E:/aaa_Ada/unityLibrary`），等待完成。
6. 导出完成后回到对话，发送导出根目录路径。

若用户只需「已有 unityLibrary 上重新编 so」，跳过本步，从 Step 3 开始。

## Step 3 — 核对导出

在导出根目录检查：

- 存在模块 `unityLibrary/`、`launcher/`（可有可无，编 so 主要靠 `unityLibrary`）
- `unityLibrary/build.gradle` 含 `BuildIl2CppTask` 与 `abiFilters 'arm64-v8a'`
- 存在 `unityLibrary/src/main/Il2CppOutputProject/`
- `jniLibs/arm64-v8a/` 至少已有 `libmain.so`、`libunity.so`

**注意：** 宿主工程里裁剪过的 `flag_unityLibrary` 通常**没有** `BuildIl2CppTask`。必须在**完整 Unity 导出工程**里编 so，再拷贝。

## Step 4 — Gradle Wrapper

Unity 2021.3 导出常见：`com.android.tools.build:gradle:4.0.1` → 需要 **Gradle 6.1.1**。

若无 Wrapper，或 Android Studio 用 Gradle 8 报错  
`org/gradle/initialization/BuildCompletionListener`：

1. 写入 `gradle/wrapper/gradle-wrapper.properties`，`distributionUrl` 指向 `gradle-6.1.1-bin.zip`（可用腾讯云镜像）。
2. 补齐 `gradlew.bat` 与 `gradle/wrapper/gradle-wrapper.jar`。
3. 只用 `.\gradlew.bat`，不要用本机全局 Gradle 8。

## Step 5 — local.properties

导出根目录 `local.properties` 示例：

```properties
sdk.dir=E\:\\yang_x\\workSpace\\AndroidPlayer\\SDK
ndk.dir=E\:/aaa_Ada/unity/21.3.6528147
```

- `ndk.dir` 优先用 Unity 配套 NDK。
- 旧 Unity 探测 SDK 失败出现 Platform Tools `0.0` 时，优先用精简 SDK，而不是最新 Studio SDK。

## Step 6 — 编译 libil2cpp.so

在**导出根目录**执行：

```powershell
$env:JAVA_HOME = 'E:\aaa_Ada\unity\jdk8u302-b08'
.\gradlew.bat :unityLibrary:BuildIl2CppTask
```

成功标志：`BUILD SUCCESSFUL`，且生成 `libil2cpp.so`。

失败时：

- 任务不存在 → 当前目录不是完整导出 / 模块名不是 `:unityLibrary`
- `BuildCompletionListener` → Gradle 版本过新，回到 Step 4
- NDK / 工具链错误 → 检查 `ndk.dir` 与 `android.ndkDirectory`

## Step 7 — 验证

```powershell
Get-ChildItem <export>\unityLibrary\src\main\jniLibs\arm64-v8a\*.so
```

必须同时存在三个 so。向用户报告路径与文件大小。

## Step 8 — 同步到宿主（可选）

用户要求接入 HJ01 等工程时：

1. 将三个 `.so` 复制到宿主 `flag_unityLibrary/src/main/jniLibs/arm64-v8a/`（或用户指定目录）。
2. 确认宿主 `abiFilters` 含 `arm64-v8a`。
3. **不要**在宿主裁剪模块上跑 `BuildIl2CppTask`。
4. 建议清理宿主模块旧的 `armeabi-v7a` / Mono 残留 build 缓存后再编 APK。

## 硬性规则

- 需要 Unity Hub / Editor 时：**暂停**，只给步骤，等用户确认。
- so 只在完整导出工程生成，再拷贝到宿主。
- 默认只做 **arm64-v8a**；用户未要求不要加其它 ABI。
- 回复用户用简体中文；路径用用户机器上的实际路径。

## 更多

- 版本兼容与排错详见 [reference.md](reference.md)
