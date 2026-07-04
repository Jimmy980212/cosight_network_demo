# NOC 集成 profile 配置

该目录用于清理操作员集成配置文件。简介描述了
`network_demo` 如何读取 OSS/NMS/CMDB 数据、提交 NOC 切换有效负载以及
提取票证或验证收据，无需硬编码端点详细信息
工作流程。

## 文件

- `operator_noc_profile.example.json`：已清理的接近生产的示例。
- `operator_noc_profile.env.example.json`：已清理的近生产示例
  其基本 URL、租户和 API 密钥通过环境提供
  变量。
- `../noc_integration_profile.template.json`：使用的通用模板
  默认集成配置文件检查器。

不要提交真实凭证、租户 ID、客户名称、私有主机名、
或原始生产有效负载。对所有机密使用环境变量引用。

## 入职步骤

如果您从空白操作员交接开始，请生成专用包
首先是骨架：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_onboarding_bundle_template.py --output-dir D:\secure\operator_onboarding_bundle
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_template_smoke.py
```

该模板复制清单和基于环境的配置文件示例，创建
`samples/README.md`，并列出了每个所需的示例有效负载。是故意的
直到真正可到达的端点和经过消毒的样本完成后才进行生产-就绪
填写的.

在索取样品之前生成操作员数据合同。它总结了
所需的规范字段、供应商映射配置文件、编辑规则以及
所有八个数据集的验证命令：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_data_contract.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir D:\secure\samples\operator_payloads --mapping-profile mock_vendor_envelope --require-redaction
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check_smoke.py
```

创建并验证外部 NOC 收据合同作为单独的结算
门。这证明票据、批准、执行和验证收据可以
在生产适用性之前映射回 `verification_closeout`
声称：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_receipt_contract.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check_smoke.py
```

在将捆绑请求发送给运营商团队之前，生成试点
交接清单，以便开放准备项目、样品要求、验证
命令和接受标准是明确的：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_pilot_handoff_checklist.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_handoff_checklist_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack_smoke.py
```

1. 将 `operator_noc_profile.env.example.json` 复制到私有配置文件路径。
2. 将 `endpoints` 和超时值替换为目标 OSS/NMS/CMDB/ticket
   系统详细信息。首选 `base_url_env`、`url_env` 或 `{ "env": "..." }`
   端点根的引用，因此清理后的配置文件不会暴露私有的
   主机名。
3. 保留 `allow_synthetic_fallback=false` 进行类似生产的验证，以便
   演示无法静默回退到本地 JSON 数据。
4. 将供应商响应映射到规范数据集
   `network_demo/adapters/vendor_field_mappings.json`。
5. 将机密存储在配置文件引用的环境变量中：

```powershell
$env:NOC_DATA_API_KEY='<redacted>'
$env:NOC_HANDOFF_API_KEY='<redacted>'
$env:NOC_RECEIPT_API_KEY='<redacted>'
$env:NOC_DATA_BASE_URL='https://oss-nms.sanitized-operator.net'
$env:NOC_HANDOFF_BASE_URL='https://tickets.sanitized-operator.net'
$env:NOC_RECEIPT_BASE_URL='https://tickets.sanitized-operator.net'
$env:NOC_TENANT='operator-staging'
```

6. 运行离线生产门禁:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_profile_check.py --profile network_demo\adapters\profiles\operator_noc_profile.example.json --production --check-env --fail-on-warnings
```

示例配置文件有意使用占位符主机，因此上面的命令
在提供真正的端点和环境变量之前应该会失败。这是预期的并且
防止模拟配置文件被误认为生产就绪。支票
还发出 `production_demo_command` 和 `production_ready`；使用
`production_ready=true` 作为真正面向 NOC 排练之前的最后一道门。
对于基于 env 的配置文件，未设置的必需变量将报告为
`unresolved_env_refs` 和 `production_ready` 保持 `false`，直到它们被设置。

设置上述变量后验证基于环境的配置文件：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_profile_check.py --profile network_demo\adapters\profiles\operator_noc_profile.env.example.json --production --check-env --fail-on-warnings
```

7. 针对经过清理的或真实的 NOC 系统验证端点可达性：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_reachability_check.py --profile D:\secure\profiles\operator_noc_profile.json
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample
```

对于 `data_sources`，可达性检查器默认为 `GET /health`，
`handoff` 和 `receipt`。用 `health_url`、`health_url_env` 或
当目标系统使用不同的非变异运行状况时 `endpoints.health`
路线。 报告编辑 URL 主机并仅保留状态代码和标头名称。

8. 校验字段与经过净化的响应样本的映射：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir <sanitized-sample-dir> --mapping-profile mock_vendor_envelope --require-redaction
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_real_api_profile_check.py --sample-dir <sanitized-sample-dir> --profile mock_vendor_envelope --require-external-samples --fail-on-warnings
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_real_api_sample_onboarding_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_real_api_sample_edge_case_smoke.py
```

烟雾命令写入 `network_demo/docs/real_api_sample_onboarding_smoke.*`
和 `network_demo/docs/real_api_sample_edge_case_smoke.*` 已消毒
临时样本路径。登机烟雾证明有效样品可以通过；的
边缘情况烟雾证明了 缺失 数据集、错误的字段映射和就绪门
坏样本路径是 blocked。对于像制作一样的排练，通过真实的
将示例目录清理到 `run_production_readiness_gate.py`
`--sample-dir`、`--require-sample-dir`、`--receipt-sample-path` 和
`--require-receipt-sample`；否则 `operator_sample_mapping` 或
`noc_receipt_contract_check` 仍然是一个开放的准备项目，并且
`production_applicable` 仍为 `false`。

9. 校验 外部回执 samples:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
```

收据检查接受单个事件对象，即具有 `receipts[]` 的对象，
或事件列表。收尾-就绪 门需要工作订单所有权，
已获批准、执行完毕，并通过核查证据。

10. 验证完整的运营商入职包：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\secure\operator_onboarding_bundle --check-env
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_edge_case_smoke.py
```

捆绑检查器期望 `operator_onboarding_manifest.json`，
`operator_noc_profile.json`、`operator_noc_profile.env.json` 或 `profile.json`
位于捆绑包根目录和包含已清理有效负载的 `samples/` 目录。使用
以`operator_onboarding_manifest.example.json`为样本申报模板
编辑状态、非变异健康检查、外部回执要求，以及
数据/安全审批。检查器还会扫描 `samples/*.json` 类似秘密
键、类似电子邮件的值、类似移动电话号码的值、原始 URL 和 IPv4
地址。烟雾使用本地模拟系统来证明明显的、编辑过的
扫描、样本映射和端点可达性检查有效，同时仍然
阻止本地配置文件被视为适用于生产；存储库基线仍然是 `production_applicable=false`。

10. 在配置文件指向可访问的系统后运行完整的集成烟雾：

```powershell
$env:NETWORK_DEMO_INTEGRATION_PROFILE_PATH='D:\secure\profiles\operator_noc_profile.json'
.venv\Scripts\python.exe network_demo\evaluation\run_integration_profile_smoke.py
```

## 规范 数据集 Coverage

| 数据集 | Real system source | Why it matters |
| --- | --- | --- |
| `kpi_samples` | OSS/NMS性能平台|检测退化和基线偏差。 |
| `alarm_events` |报警/事件平台|建立事件时间线和警报关联性。 |
| `topology` | CMDB/拓扑盘点|连接小区、传输链路、核心节点和服务。 |
| `config_snapshots`| 配置/更改平台 |发现故障窗口期间的危险变化。 |
| `tickets` |票务和投诉系统 |添加客户症状和历史工单。 |
| `fault_cases` |知识库|检索类似事件和剧本。 |
| `business_impact` | CRM/SLA/业务系统 |量化受影响的用户、SLA 风险和优先级。 |
| `action_policy`|更改政策/风险规则 |满足自动化、审批、回滚和审计需求。 |

## 生产 就绪度 Rules

- 配置文件中没有内嵌秘密。
-`operational_controls.no_inline_secrets=true`。
- `--production` 下没有占位符或本地 URL。
- 对于类似于生产的演示，没有沉默的合成回退。
-`operational_controls.allow_synthetic_fallback=false`。
- 高风险网络操作保持 `manual_only` 或 `approval_required`。
-`operational_controls.audit_required=true`。
-`operational_controls.ticket_closure_requires_external_receipts=true`。
- 回执必须保留非快乐路径状态，例如拒绝批准，
  缺失 执行证据、失败 验证和票据超时。
- 消毒的运营商样例必须通过
  `run_operator_data_contract_check.py --mapping-profile mock_vendor_envelope --require-redaction` 和
  `run_real_api_profile_check.py --require-external-samples --fail-on-warnings`
  在审查任何未来的生产适用性索赔之前；存储库基线仍然是 `production_applicable=false`。
- 样品护栏还必须证明不良或不完整的样品将被拒绝
  `run_real_api_sample_edge_case_smoke.py`。
- 外部NOC收据样品必须通过
  `run_noc_receipt_contract_check.py --require-redaction --require-closeout-ready`
  收尾前可以作为适用的生产来呈现。
- 每个报告都应公开源系统、后备状态、切换状态、
  关闭状态，以及工单可以或不可以关闭的原因。
