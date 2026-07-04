# LLM 平台轨迹冒烟检查

- 状态：`ok`
- real_api：`True`
- 后备：`False`
- production_applicable：`False`
- secret_leak_check: `True`
- actor_selected：`network_diagnosis`
- token_total：`1768`
- elapsed_ms_total：`22185.67`

## Stages

- `intent`：型号=`deepseek-v4-flash`，real_api=`True`，后备=`False`，elapsed_ms=`3318.85`，用法=`{'prompt_tokens': 381, 'completion_tokens': 106, 'total_tokens': 487}`
- `plan`：型号=`deepseek-v4-flash`，real_api=`True`，后备=`False`，elapsed_ms=`7867.33`，用法=`{'prompt_tokens': 143, 'completion_tokens': 600, 'total_tokens': 743}`
- `summary`：型号=`deepseek-v4-flash`，real_api=`True`，后备=`False`，elapsed_ms=`10999.49`，用法=`{'prompt_tokens': 80, 'completion_tokens': 458, 'total_tokens': 538}`

## 边界

该烟雾仅证明可选的 LLM API 可追溯性。它不提供真实的运营商生产证据。
