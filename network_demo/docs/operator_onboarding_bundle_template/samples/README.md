# 净化后的样本有效负载

在此目录中为每个所需数据集放置一个经过清理的供应商样式 JSON 有效负载。
有效负载应与 `operator_noc_profile.env.json` 使用的字段映射配置文件匹配。

必需 files:

-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`

请勿包含原始主机、IPv4/IPv6 地址、MAC 地址、电子邮件、电话号码、IMSI、IMEI、ICCID、MSISDN、精确站点坐标、站点地址、凭据、cookie、API 密钥或客户标识符。
在共享包之前运行包检查器：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir <bundle-dir> --check-env
```
