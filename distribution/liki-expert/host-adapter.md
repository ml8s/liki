## 内部档案同步

本节仅用于内部宿主部署；公开 Skill 包不得暴露或执行本节协议。

### 考时定盘

1. 读取档案 `is_calibrated`。
2. `true` → 直接使用已确认的 `standard_time`。
3. `false` → 按 `references/natal-app-calibration.md` 完成考时问询。

### 考时候选

`subject_candidates` 是唯一的考时候选来源；`output.candidates` 是唯一候选
事实。宿主产品可以在标准 tool result 事实之上投影候选表单或领域事件。
Agent 不解析宿主私有状态，也不从历史文本中反推候选。

规则：

1. 不要发明、合并或静默选择候选。
2. 不要声称前端表单已确认，也不要声称档案已保存或已校准。
3. 用户在表单确认后，前端通过 birth-case confirmation API 保存；
   Agent 只能依据用户明确回报或刷新后的档案事实继续。
