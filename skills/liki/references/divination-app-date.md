# 问日期（黄历择日）

> 场景：用户核心目标是选择日期。

## 流程

1. 查询黄历事实；事项适配以返回事实为准
2. 读取 `references/divination-huangli-jiri.md`（筛选）+ `references/divination-huangli-yiji.md`（宜忌解读）
3. 输出推荐日、排除日和边界

## 关键边界

- 事项取值以 MCP 契约枚举为准；表外事项先确认目标。
- 只回答日期适配；不预测事情必然成功。
