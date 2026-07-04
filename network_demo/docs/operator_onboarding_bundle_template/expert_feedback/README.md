# NOC 专家 反馈

将操作员批准的 NOC 专家评审反馈放置在此目录中。

必需 files:

- `noc_expert_feedback.json`

`noc_expert_feedback.json` 必须确认 RCA、Top3 排名、行动治理、关闭决策和 false-试点事件的调度风险。

校验 command:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_expert_feedback_audit.py --feedback-path <bundle-dir>\expert_feedback\noc_expert_feedback.json --require-production-feedback
```

请勿包含原始员工电子邮件、电话号码、客户标识符、票证 URL、IP 地址、凭证、cookie、API 密钥或订户标识符。
