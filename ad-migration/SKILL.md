---
name: ad-migration
description: >-
  Analyzes and drives Android library migration across Gitea-mapped product
  lines (T131, CST10, HJ01, Flag, Light-A2/A3, etc.): read module-index.md vs
  settings.gradle/Gradle deps, semantically merge same-purpose libraries
  (case/naming insensitive, e.g. selectFileLibrary ~ learnSelectFileLibrary,
  conver_morse_library ~ ConverMorseLibrary), build core-library matrices for
  libs used by two or more tags, and export migration spreadsheets. Use when
  the user mentions BK migration, 库迁移, module-index 核对, 核心库矩阵,
  gitea-workspace-map library inventory, or cross-repo shared-module reuse.
description_zh: >-
  面向安卓多产品线的库迁移分析与推进：按 gitea-workspace-map 读各 Tag 工程，
  核对 module-index 与 settings/依赖，按职责语义合并异名库，筛出 ≥2 工程消费的核心库并导出矩阵。
  触发词：BK 迁移、库迁移、module-index、核心库、跨仓复用、library matrix。
---

# Rule

- User should give the target migration library.
- even the migration is done in one project, dont remove the source code, just remove the project definition in settings.gradle, so that we have the chance to revert if we have some problems.
- spotless apply should be an independent commit, dont do it with other functional change, otherwise it will confuse the review.
- all the commit messages and annotations comments should written in English, never chinese.

# Workflow

## Read Migration-library-matrix
1. read the Migration-library-matrix, the targeted library row. "M" represents maven, "L" represents Local, empty cell means the the project dont need that library. Use `scripts/matrix.py show <library>`.
2. if only one or two project is marked as M, it just means that we just move the library from T131 master branch into core library, and T131 master is its only consumer.it does not means that the library in core is the golden source. next step we need to choose the golden source.
3. if most of the projects in the library row are marked as "M" (more than 2), means the library in core repo should be the golden source. then you should update the Migration-library-matrix, write a comment at the end of row, write down the golden source library name. Use `scripts/matrix.py set <library> --column 黄金源 --value "..." --comment "..."`.
4. create a folder under E:\aaa_Ada\project\migration, folder name is the target library name if we dont have it before

## Analyze the differences
1. get the golden source library name at the end of Migration-library-matrix target library row, if there is no name, means we did not pick golden source before.
2. analyze the features/functions of targeted library in all related "L" projects together with core repo's golden source library or target library (if we did not run before), **if we have the golden source library, we definitely use this to compare**. Run `scripts/inventory_module.py <library> [--alias NAME] --core <core-repo>` and `scripts/compare_classes.py <library> [--alias NAME] --core <core-repo>` first.
3. **create or update differences.md file under E:\aaa_Ada\project\migration\<target-library-name>** to list the feature differences between these projects about this library. 
4. if we already have the golden source library, we need to skip next step.

## Choose golden source
1. pick the one that have the most of the features as the recommanded golden source. and show to the user the recommanded golden source.
2. let user to decide the final golden source.
3. in core repo, create a new feature branch to do the migration. 
4. copy the golden source project library source code into core repo, e.g. SelectFileLibrary copy from HJ01 into core repo with the library name renamed as SelectFileLibrary-migration
5. update the Migration-library-matrix, write a comment at the end of row, write down the golden source name. and mark it is copy from where in a proper way. Use `scripts/matrix.py set <library> --column 黄金源 --value "..." --comment "..."`.

## Choose working project
the working project means, the final goal here is to use the golden source aar in this working project. we need to check golden source library should have all the features we need in working project.
1. based on the differences.md file, choose the one that the status is "L" and have the most feature differences with golden source library as the recommaned working project
2. show to the user the recommanded one and why, and let user to do the final decision, dont make the decision by yourself.

## Define public API
1. analyze the callstack which public APIs of the targeted library are consumed by the working project
2. analyze if the APIs are provided in the golden source.
3. export a <golden-source-project>-<working-project>-api.md file under E:\aaa_Ada\project\migration\<target-library-name> to list the apis current status to see if we can migrate.
4. waiting for the user to review the api doc, and modify, and confirm.
5. public API freeze.

## Final Plan
1. diff and see other differences between working project and golden source. Use `scripts/diff_sources.py --left <dir> --right <dir>` (ignores package and import lines).
2. conbine with previously decided docs(differences.md, <golden-source-project>-<working-project>-api.md) write a migration plan plan-<working-project>.md under E:\aaa_Ada\project\migration\<target-library-name>, list which differences are the blockers, if one side just have a bugfix, the other did not fix that, that is a fix we should be contained in golden source,not a blocker
3. the plan should list as steps, each step should only migrate one functional point, so that we can easilly review.
4. let user to review the plan until user confirm the plan.

## migration library implementation
1. in core repo, create a new feature branch to do the migration. 
2. copy the golden source project library source code into core repo, e.g. SelectFileLibrary copy from HJ01 into core repo with the library name renamed as SelectFileLibrary-migration
3. in working project, create a corresponding new branch, replace target library dependency with source code project() dependency point to core repo working branch migration library, so that we can debug with the migration version.
4. implement in core repo migration library according to the plan-<working-project>.md
5. one step one commit
6. make sure every commit build successful
7. after all steps finished, create core repo PR and notify user to verity.
8. wait for the PR merged

## update in working branch
1. consume the new <target-library-migrarion>.aar in working project.
2. create corresponding PR (PR title marked as ‘DONT MERGE’) which you should marked as migrarion in PR.

## update Migration-library-matrix
update the target library row, working project column as M-PR and add the PR link somewhere. Use `scripts/matrix.py set <library> --column <tag> --value M-PR --comment "<PR url>"`.

# Resources

Migration-library-matrix: E:\aaa_Ada\project\migration\library-core-matrix.xlsx
Scripts live next to this file: `scripts/matrix.py`, `scripts/inventory_module.py`, `scripts/compare_classes.py`, `scripts/diff_sources.py`. Inventory and compare read `C:\Users\Alpha\.agents\gitea-workspace-map.yaml`; pass `--core` for the core checkout.
