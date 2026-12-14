---
name: ad-issue-creator
description: >-
  when user request to add new feature / fix bug / create ticket, will use this skill to create ticket in gitea
description_zh: >-
  当用户提出要添加某一个功能 / 改bug / 创建ticket，使用该技能在gitea上创建对应的issue
---

# Rule

**全程与Gitea的操作都使用Gitea MCP**
**项目描述中描述性使用中文，专业术语保留英文**
label和基线分支对应关系见 [label-branch-mapping](reference/gitea-workspace-map.yaml)
用户可能已经提前手动做了一些步骤（例如已经创建了首改ticket），灵活应对接下来的步骤

# WorkFlow

1. 根据用户的描述信息，确定首改目标产品（如果未提供，则询问），以及确定需要修改的模块，
2. 参照 [label-branch-mapping]，遍历其他所有项目，记录所有具备该模块的项目以及分支
3. 将上一步确定的相关工程，找到他们对应的repo
4. 在每一个repo上创建对应的ticket，如果一个repo不同分支都需要修改，给每一个分支分别创建一个ticket
5. 除首改目标产品的ticket外，其他的ticket要在ticket dependency中加上首改ticket
6. 给各个issue打对应的label
