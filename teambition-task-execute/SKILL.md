---
name: teambition-task-execute
description: >-
  Executes a Teambition task end-to-end: read the task's tags and note, map them to a local
  workspace/branch through the shared teambition-workspace-map.yaml, check out the baseline
  branch, create a working branch, implement from the note, self-verify, and ask the user to
  verify. Multi-tag or the tag "all" means multi-project sync: change the primary target first,
  wait for the user to verify, then cherry-pick the commit to the other mapped targets. For the
  tag "all", skip projects that lack the relevant module and report the skips. When the user asks
  to merge, fast-forward the baseline and delete the working branch. When the user explicitly asks
  to push and/or close the task, push only the task's branch (never --force/--all) and move the
  task to the done column. Use when the user points to a Teambition task, task link, or task ID,
  or says to execute / implement / 执行 a Teambition task.
description_zh: >-
  端到端执行 Teambition 任务：读标签 → 查共享映射表切工作区与基线分支 → 建工作分支 → 按备注实现 →
  自检 → 请用户验证/审核 → 多目标时 cherry-pick 同步 → 用户要求时合入基线并删除工作分支 →
  用户明确要求时 push 到远端并把任务移到「已完成」。
  触发词：执行 Teambition 任务、task 链接、任务 ID、实现这个任务、push 到远端、关任务/移到 done。
  本 skill 为 Cursor 与 WorkBuddy 共用版，agent 差异见「运行环境与差异」一节。
  执行过程中将当前步骤、工作目录、基线分支、工作分支回写到 Teambition 任务（自定义字段或评论）。
---

# Teambition Task Execute

当用户指出要执行 Teambition 上某一条 task 时，严格按下列顺序执行。任一步失败则停止并说明原因，不要跳步猜路径或猜分支。

> **本文件为 Cursor / WorkBuddy 共用版。**
> 真身路径：`C:\Users\Alpha\.agents\skills\teambition-task-execute\SKILL.md`
> `C:\Users\Alpha\.cursor\skills\teambition-task-execute` 与
> `C:\Users\Alpha\.workbuddy\skills\teambition-task-execute` 均为指向它的 **junction**。
> **要改就改真身。** 不要把任意一侧替换回实体目录——那会重新造成副本漂移。
> 历史上 Cursor 版与 WorkBuddy 版内容已不一致，本版已把两边差异合并为条件分支。

## 运行环境与差异（先读这一节）

| 事项 | Cursor | WorkBuddy |
|---|---|---|
| 拉取/查询任务 | MCP 命名空间 `user-teambition`，如 `teambition_task_query` | 连接器 `teambition`，工具名形如 `mcp__teambition__teambition_task_query` |
| 补标签名 | `project.tag-query` | `mcp__teambition__teambition_project_tag-query` |
| 查用法文档 | `teambition_docs_search` → `teambition_docs_get` | `mcp__teambition__teambition_docs_search` → `mcp__teambition__teambition_docs_get` |
| 切换工作区 | `cursor-app-control.move_agent_to_root`（有分支串味坑，见「切换工作区」节） | **无该工具**，改用「工作区隔离纪律」（`git -C` 绝对路径） |
| 工作目录语义 | agent 根目录随 `move_agent_to_root` 改变 | 会话根目录不随仓库变，故一律用绝对路径 |

**共用映射表（两边都只读这一个文件）：**

```text
C:\Users\Alpha\.agents\teambition-workspace-map.yaml
```

> 旧路径 `~/.cursor/teambition-workspace-map.yaml` 与 `~/.workbuddy/teambition-workspace-map.yaml`
> 已废弃并移除，**不要再读、不要再写**。要新增/修改映射，只改上面这一个文件。

其他须知：

- 目标工程位于 `E:` 盘。Cursor 侧可直接访问；WorkBuddy 侧不在沙箱白名单内，首次访问会弹授权请求，属正常现象，授权后同会话内不再重复询问。
- 若映射表里的 `workspace` 路径不存在，**停下询问用户**，不要新建目录、不要猜测。
- 附件/文件：先 `*_upload-token-create` 拿 `uploadUrl`，PUT 字节后再把 `fileTokens` 传给目标任务工具。**绝不要把本机文件路径传给远程 MCP 工具**。
- 不主动 `push`、不主动合并、不擅自修改 Teambition **工作流状态 / 完成态 / 负责人 / 迭代**。
  用户**明确要求**「push / 关任务 / 移到 done」时，按 **Step 12** 执行（那是唯一允许的 push 与改状态入口）。
- **允许且必须**：按「执行进度回写 Teambition」在每步切换时更新任务上的**执行进度**（步骤、工作目录、基线分支、工作分支），便于中断后续跑。

## 执行进度回写 Teambition

从 **Step 1 读完 task 之后**到 **Step 12 结束或中途失败停止**，每当 **Checklist 进入新一步**（以及 Step 7/10 切换 primary / remaining 目标仓库时），必须把当前上下文写回**本条 Teambition 任务**。

### 要记录的字段

| 字段 | 说明 |
|------|------|
| **当前步骤** | Checklist 编号 + 标题，例如 `5 — 切工作区并核对基线分支` |
| **工作目录** | 当前操作的 Git 仓库根（绝对路径，正斜杠） |
| **基线分支** | 映射表或当前目标的 baseline `branch` |
| **工作分支** | 若尚未创建则写 `（未创建）`；cherry-pick 阶段写当前目标上的工作分支名 |
| **更新时间** | 本地 ISO8601，带时区，如 `2026-10-13T10:06:00+08:00` |
| **执行环境** | `Cursor` 或 `WorkBuddy`（可选） |
| **补充** | 多目标时 primary / remaining / skipped 一行摘要（可选） |

### 回写方式（按优先级）

1. **自定义字段（推荐）**  
   - 在 `C:\Users\Alpha\.agents\teambition-workspace-map.yaml` 顶层配置（可选）：

     ```yaml
     taskExecuteProgress:
       cfName: "Agent 执行进度"   # 项目内 RTF/多行文本字段名；留空则用默认名
     ```

   - 用 Teambition MCP 更新该字段为 **Markdown**（覆盖为最新快照，不要堆叠历史占满字段）：
     - Cursor：`teambition_task_customfield-rtf-update`（`taskId` + `cfName` 或 `cfId` + `markdown`）
     - WorkBuddy：`mcp__teambition__teambition_task_customfield-rtf-update`
   - 若项目尚无该字段：用 `teambition_project_customfield-query`（按 `projectId`）查是否已有同名字段；**没有则向用户说明**需要建一个 RTF/文本字段，或临时改用下方评论回写。**不要**擅自 `customfield-create`，除非用户明确要求。

2. **任务评论（fallback）**  
   当自定义字段不可用或更新失败时，发一条 **单行** 评论（Cursor `teambition_task_comment` / WorkBuddy 同名前缀），前缀固定便于检索：

   ```text
   [tb-exec] Step 5 | cwd=E:/.../HJ01/SignalTrainingManager | baseline=master | work=tb/20-voice
   ```

   不要为同一 step 重复刷评论；仅 **进入新 step** 或 **切换 workspace** 时发一条。

3. **禁止** 为进度回写而 **覆盖任务需求备注 `note`**（备注仍是 Step 7 的需求来源）。进度只写自定义字段或评论。

### Markdown 模板（写入 RTF 自定义字段）

```markdown
## Agent 执行进度（自动）

| 项 | 值 |
|----|-----|
| 当前步骤 | {stepNo} — {stepTitle} |
| 更新时间 | {isoTime} |
| 工作目录 | `{workspace}` |
| 基线分支 | `{baselineBranch}` |
| 工作分支 | `{workBranch}` |
| 执行环境 | {cursor\|workbuddy} |

{optionalOneLineExtra}
```

### Agent 纪律

- Step 1 解析出 `taskId`、`projectId` 后 **立即** 写一次进度（步骤 1）。
- Step 5～6 必须在确认 `git branch --show-current` 后再写（工作分支准确）。
- Step 10 每进入一个 `remaining` 目标，再写一次（更新 cwd / 基线 / 工作分支）。
- 任一步 **失败停止** 前写最后一次进度，步骤标题注明 `失败停止：{原因摘要}`。
- Step 12 每完成一个动作（push / 改状态）写一次，最后一次注明「已 push + 已置为已完成」。
- 用户仅要求「合并 / 关任务」时，Step 11 完成后可写最终进度；**仍不**擅自改任务完成状态（改状态只在用户明确要求后的 Step 12）。

## Checklist

复制并跟踪：

```
Teambition Task:
- [ ] 1. 解析并读取 task（含 tags、note）
- [ ] 2. 读映射表，解析目标列表（单目标 / 多目标 / all）
- [ ] 3. （仅 all）按模块存在性过滤，记录跳过工程
- [ ] 4. 选定首改目标工程
- [ ] 5. 切工作区并核对基线分支
- [ ] 6. 在基线分支上新建工作分支
- [ ] 7. 按备注实现修改并形成可 cherry-pick 的 commit
- [ ] 8. 对照任务自检
- [ ] 9. 保持当前工作区，通知用户验证 / 代码审核（含 all 跳过列表）
- [ ] 10. （仅多目标）用户验证通过后，cherry-pick 到需同步的其余目标
- [ ] 11. （仅当用户要求合入基线）合并到对应基线后，用 git branch -d 删除工作分支
- [ ] 12. （仅当用户明确要求）push 到远端并把任务移到「已完成」列（见 Step 12）
```

## Step 1 — 读取 task

用 Teambition MCP 拉取任务（Cursor：`user-teambition` 命名空间；WorkBuddy：`teambition` 连接器，工具名前缀 `mcp__teambition__`），至少拿到：

- `taskId` / 链接
- `content`（标题）
- `tagIds` / `tagNames`（缺名称时用 `enrichFields=tag` 或标签查询工具补全）
- `note`（备注；实现需求以备注为准，标题只作补充）
- `projectId`、`uniqueId`（若有）

常用工具：

- 查任务：Cursor `teambition_task_query` / WorkBuddy `mcp__teambition__teambition_task_query`；已知项目上下文时优先项目内任务查询
- 补标签名：Cursor `project.tag-query` / WorkBuddy `mcp__teambition__teambition_project_tag-query`
- 核对身份/成员：用户信息 / 成员查询工具

用户给的是链接或 ID 时先查任务；信息不全不要开始改代码。

完成后：**执行进度回写**（步骤 1；工作目录若尚未选定可写 `（待定）`，分支写 `（待定）`）。

## Step 2 — 标签映射与目标列表

每次重新读取（不要凭对话记忆）：

`C:\Users\Alpha\.agents\teambition-workspace-map.yaml`

### 解析模式

| 任务标签情况 | 含义 | 目标列表 |
|-------------|------|----------|
| 恰好 1 个 tag，且能精确匹配一条 mapping | 单工程 | 该条 `workspace` + `branch` |
| **多个** tag（≥2），各自精确匹配 | 改动需同步到多个工程/分支 | 所有命中 mapping，按 `(workspace, branch)` 去重 |
| 任一 tag 名为 **`all`**（任务标签字面为 `all`） | 候选为映射表全部工程，再按模块过滤 | yaml 中全部非空 `mappings`，按 `(workspace, branch)` 去重后，进入 Step 3 模块检查 |

匹配规则：

- 普通 tag：与 `mappings[].tag` **精确匹配**（大小写、空格一致）
- 忽略 `tag` / `workspace` 为空的条目
- 无匹配、字段为空、路径不存在 → 停下询问，禁止臆造
- 多目标 / `all` 时列出候选目标表（tag → workspace → baseline branch），再继续

完成后：**执行进度回写**（步骤 2；补充一行候选目标数量即可）。

## Step 3 — tag=`all`：按模块过滤（必须执行）

仅当任务带 **`all`** 标签时执行本步。多个具体 tag（非 `all`）不因缺模块自动跳过，除非用户另有说明。

### 确定「对应模块」

按优先级确定本次改动涉及的模块标识（可多个）：

1. 标题 / 备注中写明的模块名（如 `HandSendLibrary`、`ui_v3_Library`）
2. 尚未改代码时：从需求可唯一推断的模块目录 / Gradle 模块名
3. primary 已改完后复核：以实际改动路径所属模块为准（如 `settings.gradle` / 模块根目录名）

> **定位模块名的顺序纪律（用户明确要求）：** 先在 primary 工程里定位**真实模块名**，再拿这个模块名去其他工程比对。**禁止**用业务关键词跨仓库盲搜——既慢又容易超时/漏判。

### 检查每个候选工程

对每个候选 `(workspace, branch)`：

1. 在该 `workspace` 中检查是否存在对应模块（任一项成立即可视为「有」）：
   - 存在同名模块目录；或
   - `settings.gradle` / `settings.gradle.kts`（或等价构建文件）中 `include` 了该模块；或
   - 备注/标题指定的关键源码路径在该仓库中存在
2. **有对应模块** → 保留为同步目标
3. **无对应模块** → 记入 `skipped`（不需要同步），**不要**对其 cherry-pick 或改代码

过滤后：

- 同步目标 = 候选 − `skipped`
- 若过滤后为空：停下告知用户，并列出全部 `skipped` 原因
- 之后的 primary / remaining **只从同步目标中选取**

检查可在选定 primary 前做一轮粗筛；primary 落地后若模块集合有变，在 cherry-pick 前再核对一遍 `remaining`。

完成后（仅 `all`）：**执行进度回写**（步骤 3；`skipped` 数量摘要）。

## Step 4 — 选定首改目标（primary）

多目标或 `all`（过滤后）时：

1. 在标题或备注中查找明确指定的目标工程（路径片段、仓库名、或某个 tag 名）
2. **若已给出** → 以其为 primary（且必须在同步目标内）
3. **若未给出** → 可任选一个同步目标作为 primary（优先列表中的第一条），并明确告知用户「本次先改：…」
4. 其余同步目标记为 `remaining`，等验证通过后再处理
5. `all` 模式下同步告知：`skipped` 列表（工程 + 缺少的模块 + 「不需要同步」）

单目标时：唯一匹配即为 primary。

完成后：**执行进度回写**（步骤 4；补充 primary 的 workspace 与 baseline，工作分支仍为 `（未创建）`）。

## 切换工作区（两种环境各自的纪律）

> **Cursor 用 `move_agent_to_root`，必须先处理分支串味；WorkBuddy 没有这个工具，靠绝对路径避免跑错仓库。按你所在的环境执行对应那一套。**

### Cursor：不要把当前分支名带进下一个仓库

`move_agent_to_root` 会沿用离开前的当前分支名。目标仓库里没有这个分支时，会从目标仓库当时的 HEAD 新建同名分支。上一个仓库的工作分支因此会变成下一个仓库里、与基线提交相同的空分支。

每次调用 `move_agent_to_root` 都按下面做：

1. 离开前：源仓库工作区干净时，先切回该仓库的映射基线分支，再切换工作区。不要停在仅属于当前仓库的工作分支上调用 `move_agent_to_root`。
2. 到达后、新建工作分支前：立刻看 `git branch --show-current`。若它等于上一个仓库离开时的工作分支名，且 `git rev-parse HEAD` 与目标基线相同（相对基线没有独有提交），先切回目标基线，再用 `git branch -d` 删除这个空分支。**禁止用 `-D`**。
3. 确认当前分支已经是目标基线后，再新建本次工作分支。

### WorkBuddy：工作区隔离纪律（替代 move_agent_to_root）

WorkBuddy 没有「把 Agent 根目录切到某仓库」的工具，也**不会**把某个仓库的当前分支名带进另一个仓库。风险因此从「分支被串味」变成「命令跑错仓库」，用下面三条纪律消除：

1. **git 命令一律带仓库路径**：`git -C "<workspace>" <subcommand>`。不要依赖「上一步 cd 到了哪」。
2. **文件读写一律用绝对路径**：`<workspace>/<相对路径>`。不要用相对路径，避免落到会话工作目录里。
3. **需要 shell 相对路径时，同一次 Bash 调用内完成**：

   ```bash
   cd "E:/yang_x/workSpace/TGM_v3.1" && ls -la
   ```

每次进入一个新目标仓库，先做一次身份确认（两个命令都要跑）：

```bash
git -C "<workspace>" rev-parse --show-toplevel     # 必须是目标仓库根
git -C "<workspace>" branch --show-current         # 必须是该目标的基线分支
```

未确认前禁止改业务代码。

**反向检查**：切到下一个仓库前，确认上一个仓库没有停在本次的工作分支上（`git -C "<上一个 workspace>" branch --show-current`）。本工具不存在自动带着分支切换的行为，若发现分支不对，只可能是之前的命令跑错了仓库，停下复核。

> 若仓库里出现了一个与基线提交相同、名字却是上一个仓库工作分支的空分支，用 `git -C "<workspace>" branch -d` 删除。**禁止用 `-D`。**

## Step 5 — 切工作区并核对基线分支（primary）

1. 按「切换工作区」对应那一套切换：Cursor 先离开上一个仓库，再 `cursor-app-control.move_agent_to_root`（`rootPath` = primary 的 `workspace`）；WorkBuddy 用 `git -C "<workspace>"`，无需切换根目录
2. 在该根目录执行 git：确认干净或先告知未提交改动并征得同意后再继续。Cursor 侧若切换带入了空分支，先按上一节删除
3. `git fetch`（如需要）后检出 primary 的基线 `branch`：

   ```bash
   git -C "<workspace>" checkout "<branch>"
   ```

4. 用 `git -C "<workspace>" rev-parse --show-toplevel` 与 `git -C "<workspace>" branch --show-current` 确认：已在目标工作区且当前分支 = 基线分支
5. 未确认前禁止改业务代码

> 检出失败（分支不存在、有未提交冲突）→ 停下汇报，不要强行 `reset`。

完成后：**执行进度回写**（步骤 5；工作分支仍为 `（未创建）`）。

## Step 6 — 新建工作分支（primary）

在已确认的基线分支上创建并切换到新分支，不要直接在基线分支上改代码。

命名（可微调，保持可辨识）：

```text
tb/<uniqueId>-<short-slug>
```

- `uniqueId`：任务编号；没有则用 taskId 后 6～8 位
- `short-slug`：从标题或备注提炼的短英文/拼音片段，小写，用 `-` 连接，去掉不安全字符
- 若分支已存在：停下询问是复用还是换名

```bash
git -C "<workspace>" checkout -b "<工作分支>"
git -C "<workspace>" branch --show-current        # 复查
```

完成后：**执行进度回写**（步骤 6；填入真实工作分支名）。

## Step 7 — 按备注实现（primary）

1. 以 task `note` 为需求主来源；备注为空则用标题并问用户是否足够
2. 先读目标模块的 `AGENTS.md` / 相关 docs（若存在），再改代码
3. 只做任务范围内的修改；不顺手重构；不擅自 push
4. 能编译/单测的模块按仓库惯例做最小验证
5. **多目标 / `all`：** 实现完成后必须形成 **一条（或一组已告知用户的）commit**，供后续 cherry-pick。若用户尚未授权提交，先说明「多工程同步需要 commit，验证通过后将用该 commit cherry-pick」，并在用户同意验证流程时再提交；验证通过时若仍无 commit，先提交再 cherry-pick

进入本步时：**执行进度回写**（步骤 7）。若有 commit hash，写在补充行。

## Step 8 — 任务核对（primary）

对照备注逐条核对，向用户给出简短核对结果：

- 已完成项 / 未做或存疑项
- 改动文件与影响范围、涉及模块名
- 已跑过的验证 / 未验证项
- 若多目标 / `all`：同步目标表、primary、`remaining`、将用于 cherry-pick 的 commit hash（若已有）
- 若 `all`：必须附上 `skipped`（无对应模块、不需要同步的工程）

**不要**在未获用户明确同意时，把 Teambition 任务标为完成或改工作流状态（涉及 `update-status` 等写操作时尤其注意）。

完成后：**执行进度回写**（步骤 8）。

## Step 9 — 通知用户验证 / 审核（停下等待）

1. **保持在 primary 当前工作区**；工作分支保持检出
2. 通知用户：
   - 任务标题与链接
   - primary 工作区路径、基线分支 → 工作分支、commit（如有）
   - 请用户在 primary **验证**改动
   - 单目标：同时请用户做代码审核
   - 多目标 / `all`：说明「验证通过后，再将该 commit cherry-pick 到其余**需同步**目标」，**在用户明确说验证通过之前，不要对 remaining 做任何改动**
   - **`all` 必报：** 哪些工程因缺少对应模块被跳过、不需要同步

完成后：**执行进度回写**（步骤 9；注明「等待用户验证」）。

## Step 10 — 多目标：验证通过后 cherry-pick

仅当任务为多 tag 或 `all`，且用户明确表示 **primary 验证通过** 后执行：

对 `remaining` 中每一个需同步的 `(workspace, branch)`（**不含** `skipped`）：

1. `all` 时再确认一次该工程仍有对应模块；若仍无 → 移入 `skipped`，跳过并记录原因
2. 按「切换工作区」对应那一套切到该 `workspace`：Cursor 先切回当前仓库基线，再 `move_agent_to_root`，到达后若带入空分支先 `git branch -d` 删掉；WorkBuddy 直接 `git -C "<workspace>"`
3. **每进入一个 remaining 目标**：**执行进度回写**（步骤 10；更新 cwd / 基线 / 工作分支）
4. 确认工作区可安全操作；检出该目标的基线 `branch`
5. 新建（或检出约定好的）工作分支（命名与 primary 同系列，避免与基线同名）；检出后再次 **执行进度回写**（工作分支名）
6. 将 primary 上已确认的 commit（多个则按用户指定顺序）cherry-pick：

   ```bash
   git -C "<workspace>" cherry-pick <commit...>
   ```

7. 冲突：停止并汇报文件列表，协助解决；不要 `--abort` 后假装成功，也不要强行跳过除非用户同意；冲突停止前 **执行进度回写**（补充 `失败停止：cherry-pick 冲突`）
8. cherry-pick 成功后简要说明该目标的结果

全部处理完后 **必须告知用户**：

- 已 cherry-pick 成功的目标（路径、分支、commit）
- 失败 / 冲突待处理的目标
- **`all` 下跳过、不需要同步的工程**（缺哪些模块）
- **保持在最后一个成功操作的工作区**（或用户指定的工作区），请用户对其余已同步工程做审核 / 验证
- 仍不擅自 push、不擅自关闭 Teambition 任务

同一 `workspace` 下多个基线 `branch` 视为不同目标，需分别检出基线并各做一次 cherry-pick（或各建工作分支再 pick）。

## Step 11 — 合入基线后删除工作分支

仅当用户明确要求把改动合入基线（主分支）后执行。未要求时不要合并，也不要删除工作分支。

对每一个已合入的目标：

1. 按「切换工作区」对应那一套进入该仓库，并检出对应基线分支
2. 将工作分支合入基线。能快进则 `git merge --ff-only`；不能快进时做普通合并并说明，不要 rebase，不要强行覆盖基线
3. 确认工作分支的提交已经在它对应的基线上（`git -C "<ws>" merge-base --is-ancestor <工作分支> <基线>` 成功）
4. 先检出这条基线，再 `git -C "<ws>" branch -d <工作分支>`。`-d` 看的是当前 HEAD，停在别的基线上会误判为未合并
5. `-d` 因未合并而拒绝时：停止并说明，禁止改用 `-D`
6. 同一仓库有多条基线时，每条基线只删除合入该基线的那条工作分支

合完后告知用户：各基线分支与提交、已删除的工作分支、未删除及原因。仍不擅自 push、不擅自关闭 Teambition 任务（用户明确要求时走 **Step 12**）。

每合入一个目标并删除工作分支后：**执行进度回写**（步骤 11；工作分支可写 `（已合入并删除）` 或下一目标分支名）。

## Step 12 — 收尾：push 到远端 + 任务移到「已完成」列

**前置条件：仅当用户明确要求**（例如「push 到远端」「把任务关了/移到 done」「完成任务」）。
用户没说就不要做，也不要把这两件事当成 Step 11 的附带动作。

### 12.1 push 到远端

1. **先查差异**，确认要推什么、以及远端是否有本地没有的提交：

   ```bash
   git -C "<workspace>" fetch origin
   git -C "<workspace>" rev-list --left-right --count origin/<branch>...<branch>   # 左=behind 右=ahead
   git -C "<workspace>" log --oneline origin/<branch>..<branch>                    # 列出待推 commit
   ```

2. `behind > 0`（远端有新提交）→ **停下汇报**，让用户决定 fetch/rebase/merge，**不要**顺手 rebase 或强推。
3. 只 push **本次任务相关**的基线分支。同一个 workspace 里的其它分支（例如已经和 origin 同步的 `master`）**不要顺手推**；若它确实有未推提交，只报告，等用户点头。
4. 列出待推 commit 后再执行：

   ```bash
   git -C "<workspace>" push origin "<branch>"
   ```

5. **禁止** `--force` / `--force-with-lease` / `--mirror` / 一次推所有分支（`--all`）。
6. push 失败（鉴权、被拒、non-fast-forward）→ 原样汇报输出，**不要**改用强推绕过。

push 后：**执行进度回写**（步骤 12；补充 `已 push：<old>..<new> -> origin/<branch>`）。

### 12.2 把任务移到「已完成」

1. 先确认当前状态，避免重复流转：

   - `task.query`（`enrichFields=tfs` 或 `fields=[tfsName, isDone]`）→ **权威**
   - `task.tfs-available` 只作参考（它说明自己「不是后端权威结果」）
   - 目标状态名从工作流里取：常用 `已完成`（`kind=end`）；不要臆造状态名

2. 已处于「已完成」（`isDone=true`）→ 不要再调更新，直接汇报。
3. 否则调用（Cursor `teambition_task_update-status` / WorkBuddy `mcp__teambition__teambition.task.update-status`）：

   - 二选一传 `tfsName` 或 `taskflowstatusId`
   - **建议带 `tfsUpdateNote`**：写清改了什么、落到哪些分支/commit、做了哪些验证、**没做哪些验证**（如实写「仅离线编译通过，未做实机验证」）

4. ⚠️ **已知坑：该接口可能返回 `MCP error -32603: Internal error`，但服务端其实已经改成功了。**
   遇到该报错时：

   - **不要**立刻换参数重试第二第三次（容易重复流转）
   - **先回查** `task.query` 的 `isDone` / `tfsName` 确认真实结果
   - 回查显示已是「已完成」→ 按成功汇报，并注明接口报错但服务端已生效
   - 回查仍不是 → 再换另一种参数（`tfsName` ↔ `taskflowstatusId`）试一次仍失败，就停下汇报

5. **只改工作流状态**。负责人、执行人、迭代、完成时间、标签等一律不动，除非用户另有明确要求。

改状态后：**执行进度回写**（步骤 12；注明「已 push + 已置为已完成」）。

### 12.3 汇报

向用户给出：推送的仓库/分支/提交区间、其它未推分支及其原因、任务当前状态、
以及**仍未验证的项**（实机、串口、音频、UI 等），提醒这些还没验。

## 禁止事项

- 映射未命中时猜测 workspace/branch
- 未确认工作区与基线分支就改代码（Cursor 侧＝未正确 `move_agent_to_root`/未切基线；WorkBuddy 侧＝命令跑错仓库）
- 在映射基线分支上直接提交业务改动（应在新建分支上改）
- 多目标时在用户验证 primary **之前**就改 remaining 或 cherry-pick
- tag=`all` 时对无对应模块的工程仍执行同步 / cherry-pick
- tag=`all` 结束时不汇报 `skipped` 列表
- force-push、hard reset、丢弃用户已有改动
- 未要求就 push、合并或关闭 Teambition 任务；用户要求时也必须按 **Step 12** 走（先查差异/先查状态，禁止 `--force` 与 `--all` 推送）
- `update-status` 报 `MCP error -32603` 后不回查就反复重试（该报错常常「报错但已成功」，盲重试会重复流转）
- 执行 task execute 时 **跳过** 进度回写（除非 Teambition MCP 完全不可用，并在对话中说明）
- 用进度回写 **覆盖或改写** 任务需求备注 `note`
- 合入基线后留下本次工作分支不删
- 用 `git branch -D` 删除工作分支
- 把本机文件系统路径传给远程 Teambition MCP 工具
- 在 `~/.cursor/skills/` 或 `~/.workbuddy/skills/` 下新建同名实体目录（会再次造成副本漂移）
