---
name: ad-gitea-issue-execute
description: >-
  Executes a Gitea issue end-to-end:
  Gitea issue, issue link, or issue number, or says to execute / implement / 执行 a Gitea 工单.
description_zh: >-
  端到端执行 Gitea 工单：
  触发词：执行 Gitea 工单、issue 链接、工单号、label、all。
  本 skill 为 Cursor 与 WorkBuddy 共用版。进度只写工单评论，不改正文。
---

# Gitea Issue Execute

当用户指出要执行当前 Gitea 上某一条 issue 时，严格按下列顺序执行。任一步失败则停止并说明原因，不要跳步猜路径、猜分支或猜仓库。

> **本文件为 Cursor / WorkBuddy 共用版。**
> 真身路径：`C:\Users\Alpha\.agents\skills\ad-gitea-issue-execute\SKILL.md`
> `C:\Users\Alpha\.cursor\skills\ad-gitea-issue-execute` 与
> `C:\Users\Alpha\.workbuddy\skills\ad-gitea-issue-execute` 均为指向它的 **junction**。
> **要改就改真身。**

## Rule

**全程与Gitea的操作都使用Gitea MCP**
**代码注释以及commit信息都用英文**
**不要切换工作区，需要将问题同步到其他工作区的时候，在gitea issue中留下comment，给别的工作区的负责人来进行继续操作**
**如果切分支，拉取新代码之前，工作区不干净，读取ticket中是否有相关的提示，如果没有，通知用户来决策如何处理工作区**
**删除分支之前，确认本地没有未提交到远端的修改**
**spotlessApply和功能修改要分开提交，以免干扰用户review真实代码**

其他须知：

- 不主动合并基线、不擅自关闭 issue、不改负责人、里程碑或其它 label。
最后一次 review 结束后，按 **Step 11** push **工作分支**并开 PR。除此之外不 push。
用户**明确要求**关闭工单时，按 **Step 13** 执行。
- **允许且必须**：按「执行进度回写」在关键步骤，例如在工程上开了分支，分支已开PR等。

## Flow

1. 确定自己当前的工作分支以及对应的远程gitea repo
2. 信息读取：解析并读取 issue（标题、正文、labels）
3. 基线分支更新代码，按label找到对应的基线分支，并**拉取基线分支的最新代码**
4. 创建新分支
   1. 在更新的基线分支的基础上，新建工作区以feature/-，chore/-, bugfix/-开头，按类型选择 *
   2. 将新建的工作分支写回issue comment.
5. 查看issue ticket中dependencies中是否有关联的issue
   1. 如果有，读取关联issue中PR，将PR中的commits直接cherry-pick到本branch，直接跳转到步骤9
   2. 如果没有，说明这次为首改，继续执行
6. 按照issue正文进行代码编写，一次修改的改动要独立，一个问题可以拆分成多个独立commit便于review
7. 对照工单自检，自检通过后提交commit
8. 执行cursor review-bugbot进行bug检查，若有需要修改的问题，按照每条修改分别提交commit
9. 完成之后，在工作分支上向基线提交PR，写comment带上PR链接, 等待用户验证
10. 给该条issue打上review标签，等待用户验证
10. （仅当用户要求合入基线）合并后用 git branch -d 删除工作分支，写comment
11. （仅当用户明确要求）把 issue 设为 closed

## 新建工作分支

```bash
git -C "<workspace>" checkout -b "feature/<index>-<short-slug>"
git -C "<workspace>" branch --show-current
```

## 按正文实现

1. 以 issue `body` 为需求主来源。正文为空则用标题，并问用户是否足够
2. 只做工单范围内的修改；不顺手重构；不擅自 push
3. 能编译或单测的模块按仓库惯例做最小验证
4. **有 remaining 时：** 实现完成后必须形成一条（或一组已告知用户的）commit，供后续 cherry-pick。用户尚未授权提交时，先说明同步需要 commit，同意验证流程后再提交

## Tips
合并后删除本地工作分支，需要先 checkout / pull master（受保护基线流程），再 git branch -d