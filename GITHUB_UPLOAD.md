# GitHub 上传说明

本目录可作为 GitHub 仓库根目录使用。项目主体包含 Co-Sight 基础工程和 `network_demo` NetSight-CoPilot 网络运维演示包。

## 上传前检查

以下内容应保留在工作区，但不会上传：

- `.env`、`.venv/`、`.vscode/`
- Python 缓存、`.pytest_cache/`、`.ruff_cache/`
- `network_demo/docs/competition_cockpit/node_modules/`
- `network_demo/docs/competition_cockpit/test-results/`
- `network_demo/runtime_runs/`
- `logs/`、`build/`、`dist/`

这些路径已由 `.gitignore` 排除。不要把真实 API key、运营商生产数据或外部系统凭据写入仓库。

## GitHub 上传命令

在本目录执行：

```powershell
git status --short
git add .gitignore .gitattributes GITHUB_UPLOAD.md LICENSE README.md README-zh.md requirements.txt setup.py CoSight.py llm.py config actors app cosight_server network_demo tools 0.md network_demo技术方案.md output
git diff --cached --name-only
git diff --cached --check
git commit -m "chore: prepare GitHub upload package"
git branch -M main
git remote add origin <YOUR_GITHUB_REPOSITORY_URL>
git push -u origin main
```

如果远程仓库已经存在，请先用 `git remote -v` 检查地址；不要使用 `git add .`，以便显式确认上传文件。

## 推荐打开顺序

1. `network_demo/docs/submission_index.md`
2. `network_demo/docs/competition_cockpit/index.html`
3. `network_demo/docs/final_submission_package.md`
4. `network_demo/docs/final_award_check.md`
5. `network_demo/docs/production_readiness_gate.md`
6. `network_demo技术方案.md`

## 验证命令

```powershell
python -m pytest -q network_demo/tests
npm --prefix network_demo\docs\competition_cockpit test
python -X utf8 network_demo\runtime_api\serve.py --smoke
python -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
python -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
python -X utf8 network_demo\evaluation\run_production_readiness_gate.py
python -X utf8 network_demo\evaluation\run_final_award_check.py
```

最终口径必须保持：`competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。当前数据为 synthetic/replay；四项生产 blocker 仍需外部证据闭环。
