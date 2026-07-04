# Sanitized NOC 回执 Samples

将已清理的外部 NOC 收尾收据样本放入此目录中。

必需 files:

- `noc_receipts.json`

`noc_receipts.json` 必须包含票据、批准、执行和验证收据。
它必须通过 NOC 收据合约、编辑扫描和平仓 就绪 门，然后该捆绑包才能用于受控作用。

校验 commands:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path <bundle-dir>\receipts\noc_receipts.json --require-redaction --require-closeout-ready
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_receipt_edge_case_smoke.py
```

请勿包含原始外部票证 URL、运营商工作人员电子邮件、电话号码、IPv4/IPv6 地址、MAC 地址、IMSI、IMEI、ICCID、MSISDN、精确站点坐标、站点地址、凭据、cookie、API 密钥或客户标识符。
