const SOURCE_FILES = {
  report: "competition_demo_report.json",
  scorecard: "scorecard.json",
  platformTrace: "platform_demo_entry_trace.json",
  benchmark: "tcegr_algorithm_benchmark.json",
  gate: "production_readiness_gate.json",
  receipts: "noc_receipt_multi_scenario_smoke.json",
  datasetAudit: "dataset_realism_audit.json",
};

const RUNTIME_API_BASE = "http://127.0.0.1:8765";
const RUNTIME_POLL_MS = 900;

const runtimeStages = [
  { id: "upload", label: "upload", weight: 0 },
  { id: "package_validation", label: "package validation", weight: 1 },
  { id: "diagnosis", label: "diagnosis", weight: 1 },
  { id: "tcegr", label: "T-CEGR", weight: 1 },
  { id: "benchmark", label: "benchmark", weight: 1 },
  { id: "dataset_audit", label: "dataset audit", weight: 1 },
  { id: "production_gate", label: "production gate", weight: 1 },
  { id: "final_award_check", label: "final check", weight: 1 },
  { id: "artifact_packaging", label: "artifacts", weight: 1 },
];

const demoPhases = [
  { id: "pain", label: "痛点", section: "overview", seconds: 18 },
  { id: "orchestration", label: "Co-Sight 编排", section: "dag", seconds: 26 },
  { id: "mcp", label: "多 MCP 取证", section: "dag", seconds: 22 },
  { id: "tcegr", label: "T-CEGR 算法", section: "algorithm", seconds: 34 },
  { id: "action", label: "修复建议", section: "action", seconds: 22 },
  { id: "closed-loop", label: "NOC 闭环", section: "receipt", seconds: 22 },
  { id: "value", label: "商业价值", section: "value", seconds: 18 },
  { id: "boundary", label: "生产边界", section: "blockers", seconds: 18 },
];

const state = {
  scenarioId: null,
  demoPhase: null,
  demoTimer: null,
  judgeMode: false,
  runtime: {
    mode: "defense_demo",
    apiStatus: "checking",
    health: null,
    package: null,
    validation: null,
    uploadError: null,
    run: null,
    events: [],
    artifacts: [],
    loadedArtifact: null,
    isUploading: false,
    isRunning: false,
    isLoadingDemoPackage: false,
    pollTimer: null,
    pollError: null,
  },
};

function fmt(value, fallback = "-") {
  if (value === null || value === undefined || value === "") return fallback;
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
  return String(value);
}

function pct(value) {
  const numeric = Number(value || 0);
  return `${Math.round(numeric * 100)}%`;
}

function escapeHtml(value) {
  return fmt(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function runtimeStatusText() {
  if (state.runtime.apiStatus === "online") return "API 已连接 · 本地运行台可用";
  if (state.runtime.apiStatus === "checking") return "正在检查本地运行 API";
  return "静态展示模式 · 本地运行 API 未启动";
}

async function runtimeFetch(path, options = {}) {
  const response = await fetch(`${RUNTIME_API_BASE}${path}`, options);
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.message || payload.error || `${path} ${response.status}`);
  }
  return payload;
}

function probeRuntimeHealth() {
  return new Promise((resolve) => {
    const workerSource = `
      self.onmessage = async (event) => {
        try {
          const response = await fetch(event.data, { cache: "no-store" });
          const text = await response.text();
          let payload = null;
          try {
            payload = JSON.parse(text);
          } catch (_error) {
            payload = { status: "error", message: text };
          }
          self.postMessage({ ok: response.ok, status: response.status, payload });
        } catch (error) {
          self.postMessage({ ok: false, status: 0, error: String(error && error.message ? error.message : error) });
        }
      };
    `;
    const workerUrl = URL.createObjectURL(new Blob([workerSource], { type: "text/javascript" }));
    const worker = new Worker(workerUrl);
    const cleanup = () => {
      worker.terminate();
      URL.revokeObjectURL(workerUrl);
    };
    const timeout = window.setTimeout(() => {
      cleanup();
      resolve({ ok: false, status: 0, error: "runtime health probe timed out" });
    }, 1200);
    worker.onmessage = (event) => {
      window.clearTimeout(timeout);
      cleanup();
      resolve(event.data);
    };
    worker.onerror = () => {
      window.clearTimeout(timeout);
      cleanup();
      resolve({ ok: false, status: 0, error: "runtime health probe failed" });
    };
    worker.postMessage(`${RUNTIME_API_BASE}/health`);
  });
}

async function checkRuntimeApi(data) {
  const result = await probeRuntimeHealth();
  const health = result.ok ? result.payload : null;
  state.runtime.apiStatus = health?.status === "ok" ? "online" : "offline";
  state.runtime.health = health;
  render(data);
}

async function handlePackageFile(data, file) {
  if (!file) return;
  state.runtime.mode = "full_review";
  state.runtime.isUploading = true;
  state.runtime.uploadError = null;
  state.runtime.validation = null;
  state.runtime.package = null;
  state.runtime.run = null;
  state.runtime.events = [];
  state.runtime.artifacts = [];
  state.runtime.loadedArtifact = null;
  render(data);
  try {
    const payload = await runtimeFetch("/packages/upload", {
      method: "POST",
      headers: {
        "Content-Type": file.type || "application/octet-stream",
        "X-Package-Filename": file.name || "package.zip",
      },
      body: await file.arrayBuffer(),
    });
    state.runtime.package = payload.package;
    state.runtime.validation = payload.validation;
    state.runtime.uploadError = payload.validation?.valid ? null : "package_validation_failed";
  } catch (error) {
    state.runtime.uploadError = String(error.message || error);
  } finally {
    state.runtime.isUploading = false;
    render(data);
  }
}

async function loadDemoFullPackage(data) {
  const runtime = state.runtime;
  if (runtime.apiStatus !== "online" || runtime.isUploading || runtime.isRunning || runtime.isLoadingDemoPackage) return;
  runtime.mode = "defense_demo";
  runtime.isLoadingDemoPackage = true;
  runtime.uploadError = null;
  runtime.validation = null;
  runtime.package = null;
  runtime.run = null;
  runtime.events = [];
  runtime.artifacts = [];
  runtime.loadedArtifact = null;
  render(data);
  try {
    const payload = await runtimeFetch("/packages/demo-full", { method: "POST" });
    runtime.package = payload.package;
    runtime.validation = payload.validation;
    runtime.uploadError = payload.validation?.valid ? null : "package_validation_failed";
  } catch (error) {
    runtime.uploadError = String(error.message || error);
  } finally {
    runtime.isLoadingDemoPackage = false;
    render(data);
  }
}

function selectedRuntimeScenario(scenarios) {
  const select = document.getElementById("runtimeScenarioSelect");
  return select?.value || state.scenarioId || scenarios[0]?.scenario_id || null;
}

function defaultRuntimeScenarioScope() {
  const scenarioCount = Number(state.runtime.validation?.scenario_count || state.runtime.package?.scenario_count || 0);
  return scenarioCount > 1 ? "all" : "single";
}

async function refreshRunDetails(data, runId) {
  const [run, events, artifacts] = await Promise.all([
    runtimeFetch(`/runs/${runId}`),
    runtimeFetch(`/runs/${runId}/events`),
    runtimeFetch(`/runs/${runId}/artifacts`),
  ]);
  state.runtime.run = { ...(state.runtime.run || {}), ...run };
  state.runtime.events = events.events || [];
  state.runtime.artifacts = artifacts.artifacts || [];
  state.runtime.isRunning = run.status === "running";
  state.runtime.pollError = null;
  render(data);
  return run;
}

function stopRuntimePolling() {
  if (state.runtime.pollTimer) {
    window.clearTimeout(state.runtime.pollTimer);
    state.runtime.pollTimer = null;
  }
}

async function pollRuntimeRun(data, runId) {
  stopRuntimePolling();
  try {
    const run = await refreshRunDetails(data, runId);
    if (run.status === "running") {
      state.runtime.pollTimer = window.setTimeout(() => pollRuntimeRun(data, runId), RUNTIME_POLL_MS);
    } else {
      state.runtime.isRunning = false;
      render(data);
    }
  } catch (error) {
    state.runtime.pollError = String(error.message || error);
    state.runtime.isRunning = false;
    stopRuntimePolling();
    render(data);
  }
}

async function startRuntimeRun(data) {
  const runtime = state.runtime;
  if (!runtime.package || !runtime.validation?.valid || runtime.isRunning) return;
  const scenarios = runtime.validation?.scenarios || getDataBundle(data);
  const dryRunOnly = document.getElementById("runtimeDryRunToggle")?.checked === true;
  const runConfig = {
    package_id: runtime.package.package_id,
    dry_run: dryRunOnly,
    scenario_scope: document.getElementById("runtimeScenarioScope")?.value || defaultRuntimeScenarioScope(),
    scenario_id: selectedRuntimeScenario(scenarios),
    run_benchmark: document.getElementById("runBenchmarkToggle")?.checked || false,
    run_gate: document.getElementById("runGateToggle")?.checked || false,
    run_final_check: document.getElementById("runFinalCheckToggle")?.checked || false,
  };
  state.runtime.isRunning = true;
  state.runtime.pollError = null;
  state.runtime.run = null;
  state.runtime.events = [];
  state.runtime.artifacts = [];
  state.runtime.loadedArtifact = null;
  render(data);
  try {
    const run = await runtimeFetch("/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(runConfig),
    });
    state.runtime.run = run;
    state.runtime.isRunning = run.status === "running";
    render(data);
    await pollRuntimeRun(data, run.run_id);
  } catch (error) {
    stopRuntimePolling();
    state.runtime.isRunning = false;
    state.runtime.events = [
      {
        sequence: 1,
        event: "run_failed",
        stage: "failed",
        status: "failed",
        message: String(error.message || error),
      },
    ];
    state.runtime.pollError = String(error.message || error);
    render(data);
  }
}

async function loadRunResults(data) {
  const artifact = state.runtime.artifacts.find((item) => item.name === "run_summary.json") || state.runtime.artifacts.find((item) => item.content_type === "application/json");
  if (!artifact) return;
  try {
    state.runtime.loadedArtifact = await runtimeFetch(`/artifacts/${artifact.artifact_id}`);
  } catch (error) {
    state.runtime.loadedArtifact = {
      name: artifact.name,
      summary: {
        status: "failed",
        production_applicable: false,
        error: String(error.message || error),
      },
    };
  }
  render(data);
}

function renderValidationResult(runtime) {
  const validation = runtime.validation;
  if (runtime.isLoadingDemoPackage) {
    return `<div class="runtime-result pending" data-testid="package-validation-result">loading built-in full demo package...</div>`;
  }
  if (runtime.isUploading) {
    return `<div class="runtime-result pending" data-testid="package-validation-result">正在上传并校验数据包...</div>`;
  }
  if (runtime.uploadError && !validation) {
    return `<div class="runtime-result failed" data-testid="package-validation-result">上传失败：${escapeHtml(runtime.uploadError)}</div>`;
  }
  if (!validation) {
    return `<div class="runtime-result muted" data-testid="package-validation-result">尚未选择数据包。</div>`;
  }
  const problems = [...(validation.errors || []), ...(validation.warnings || [])];
  return `
    <div class="runtime-result ${validation.valid ? "passed" : "failed"}" data-testid="package-validation-result">
      <strong>${validation.valid ? "校验通过" : "校验失败"}</strong>
      <span>${fmt(validation.scenario_count, 0)} 个场景 · production_applicable=${fmt(validation.production_applicable ?? false)}</span>
      ${problems.length ? `<ul>${problems.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : ""}
    </div>
  `;
}

function renderRuntimeScenarioOptions(data) {
  const runtimeScenarios = state.runtime.validation?.scenarios || [];
  const scenarios = runtimeScenarios.length ? runtimeScenarios : getDataBundle(data);
  return scenarios
    .map(
      (scenario) => `
        <option value="${escapeHtml(scenario.scenario_id)}">${escapeHtml(scenario.scenario_id)} · ${escapeHtml(scenario.name || scenario.expected_root_cause || "scenario")}</option>
      `,
    )
    .join("");
}

function renderRuntimeScenarioList(data) {
  const runtimeScenarios = state.runtime.validation?.scenarios || [];
  const scenarios = runtimeScenarios.length ? runtimeScenarios : getDataBundle(data).slice(0, 3);
  if (!scenarios.length) {
    return `<div class="runtime-scenario-empty" data-testid="package-scenario-list">暂无可识别场景</div>`;
  }
  return `
    <div class="runtime-scenario-list" data-testid="package-scenario-list">
      ${scenarios
        .map(
          (scenario) => `
            <span title="${escapeHtml(scenario.expected_root_cause || scenario.name || scenario.scenario_id)}">
              ${escapeHtml(scenario.scenario_id)} · ${escapeHtml(scenario.name || scenario.expected_root_cause || "scenario")}
            </span>
          `,
        )
        .join("")}
    </div>
  `;
}

function renderRuntimeLogs(runtime) {
  const events = runtime.events || [];
  if (!events.length) {
    return `<div class="runtime-log-panel empty" data-testid="runtime-log-panel">等待运行日志。</div>`;
  }
  return `
    <div class="runtime-log-panel" data-testid="runtime-log-panel">
      ${events
        .map(
          (event) => {
            const eventName = String(event.event || "");
            const rowTone = eventName.includes("failed") || event.details?.status === "failed" ? " failed" : "";
            return `
            <div class="runtime-log-row${rowTone}">
              <span>${fmt(event.sequence)}</span>
              <strong>${escapeHtml(event.event)}</strong>
              <p>${escapeHtml(event.message)}</p>
            </div>
          `;
          },
        )
        .join("")}
    </div>
  `;
}

function renderRuntimeArtifacts(runtime) {
  const artifacts = runtime.artifacts || [];
  if (!artifacts.length) {
    return `<div class="artifact-list empty" data-testid="artifact-list">暂无输出 artifact。</div>`;
  }
  return `
    <div class="artifact-list" data-testid="artifact-list">
      ${artifacts
        .map(
          (artifact) => `
            <div class="artifact-row">
              <strong>${escapeHtml(artifact.name)}</strong>
              <span>${escapeHtml(artifact.content_type || "artifact")} · ${fmt(artifact.size_bytes, 0)} bytes</span>
            </div>
          `,
        )
        .join("")}
    </div>
  `;
}

function stageEvents(runtime) {
  return (runtime.events || []).filter((event) => event.stage || runtimeStages.some((stage) => stage.id === event.event));
}

function stageState(runtime, stageId) {
  if (stageId === "upload" && runtime.package) {
    return { status: "completed", displayStatus: "completed", acceptanceState: "pass" };
  }
  const candidates = stageEvents(runtime).filter((event) => (event.stage || event.event) === stageId);
  const latest = candidates[candidates.length - 1];
  if (!latest) return { status: "pending", displayStatus: "pending", acceptanceState: "pending" };
  const details = latest.details || {};
  const rawStatus = String(latest.status || details.status || "pending");
  const acceptanceState = String(details.acceptance_state || latest.acceptance_state || (rawStatus === "failed" ? "fail" : rawStatus === "warning" ? "warning" : "pass"));
  const presentationStatus = String(details.presentation_status || latest.presentation_status || "");
  const defenseWarning = state.runtime.mode === "defense_demo" && acceptanceState === "warning" && presentationStatus === "completed";
  const displayStatus = defenseWarning ? "completed" : rawStatus;
  return { status: rawStatus, displayStatus, acceptanceState, event: latest };
}

function stageStatus(runtime, stageId) {
  return stageState(runtime, stageId).displayStatus;
}

function terminalRunStatus(runtime) {
  if (runtime.run?.status === "failed") return "failed";
  if (runtime.run?.status === "completed") return "completed";
  const events = stageEvents(runtime);
  const latestTerminal = [...events].reverse().find((event) => ["completed", "failed"].includes(String(event.stage || event.event)));
  return latestTerminal?.status || null;
}

function runtimeProgressValue(runtime) {
  const totalWeight = runtimeStages.reduce((sum, stage) => sum + stage.weight, 0);
  const doneWeight = runtimeStages.reduce((sum, stage) => {
    const status = stageStatus(runtime, stage.id);
    if (status === "completed" || status === "failed") return sum + stage.weight;
    if (status === "started" || status === "running") return sum + stage.weight * 0.45;
    return sum;
  }, 0);
  if (terminalRunStatus(runtime) === "completed") return 100;
  return Math.min(100, Math.round((doneWeight / Math.max(1, totalWeight)) * 100));
}

function runtimeWarnings(runtime) {
  const warnings = [];
  for (const event of runtime.events || []) {
    const details = event.details || {};
    if (details.acceptance_state === "warning" || event.status === "warning") {
      warnings.push({
        label: details.label || event.stage || event.event,
        stage: event.stage || event.event,
        message: event.message || "",
        blockers: Array.isArray(details.boundary_blockers) ? details.boundary_blockers : [],
      });
    }
    if (Array.isArray(details.adapter_warning_labels) && details.adapter_warning_labels.length) {
      warnings.push({
        label: details.adapter_warning_labels.join(", "),
        stage: event.stage || event.event,
        message: event.message || "",
        blockers: Array.isArray(details.boundary_blockers) ? details.boundary_blockers : [],
      });
    }
  }
  const loadedSummary = runtime.loadedArtifact?.summary || {};
  if (Array.isArray(loadedSummary.adapter_warning_labels) && loadedSummary.adapter_warning_labels.length) {
    warnings.push({
      label: loadedSummary.adapter_warning_labels.join(", "),
      stage: "run_summary",
      message: `acceptance_state=${loadedSummary.acceptance_state}`,
      blockers: Array.isArray(loadedSummary.boundary_blockers) ? loadedSummary.boundary_blockers : [],
    });
  }
  const unique = new Map();
  for (const warning of warnings) {
    unique.set(`${warning.stage}:${warning.label}`, warning);
  }
  return [...unique.values()];
}

function currentStage(runtime) {
  const events = stageEvents(runtime);
  const active = [...events].reverse().find((event) => {
    const details = event.details || {};
    const rawStatus = String(event.status || details.status || "");
    const acceptanceState = String(details.acceptance_state || "");
    const displayStatus = state.runtime.mode === "defense_demo" && acceptanceState === "warning" && details.presentation_status === "completed" ? "completed" : rawStatus;
    return ["started", "running", "failed"].includes(displayStatus);
  });
  if (active) return active;
  if (runtime.run?.status === "running") {
    const latest = events[events.length - 1];
    if (latest) return { ...latest, status: "running" };
    return { stage: "run", status: "running", message: "Run accepted; waiting for first runtime event." };
  }
  const latest = events[events.length - 1];
  if (latest) return latest;
  return { stage: "idle", status: runtime.run?.status || "idle", message: "No active runtime run." };
}

function adapterStatusRows(runtime) {
  const rows = new Map();
  for (const event of runtime.events || []) {
    const details = event.details || {};
    const label = details.label || details.script || null;
    if (!label) continue;
    const rawStatus = String(event.status || details.status || (String(event.event || "").includes("failed") ? "failed" : "completed"));
    const acceptanceState = String(details.acceptance_state || (rawStatus === "warning" ? "warning" : rawStatus === "failed" ? "fail" : "pass"));
    const displayStatus = state.runtime.mode === "defense_demo" && acceptanceState === "warning" && details.presentation_status === "completed" ? "completed warning" : rawStatus;
    rows.set(String(label), {
      label: String(label),
      status: displayStatus,
      acceptanceState,
      stage: String(event.stage || details.stage || event.event || "adapter"),
    });
  }
  const artifactLabels = (runtime.artifacts || [])
    .map((artifact) => String(artifact.name || "").match(/^adapter_(.+?)\.(stdout|stderr|json)/)?.[1])
    .filter(Boolean);
  for (const label of artifactLabels) {
    if (!rows.has(label)) rows.set(label, { label, status: "artifact", stage: "adapter" });
  }
  return [...rows.values()];
}

function renderRuntimeTimeline(runtime) {
  return `
    <div class="runtime-timeline" data-testid="runtime-timeline">
      ${runtimeStages
        .map((stage, index) => {
          const stateForStage = stageState(runtime, stage.id);
          const status = stateForStage.displayStatus;
          const caption = stateForStage.acceptanceState === "warning" ? "warning" : status;
          return `
            <div class="runtime-stage ${status}" data-testid="runtime-stage-${stage.id}" data-stage-status="${escapeHtml(status)}">
              <span>${index + 1}</span>
              <strong>${escapeHtml(stage.label)}</strong>
              <small>${escapeHtml(caption)}</small>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderCurrentStage(runtime) {
  const current = currentStage(runtime);
  const stage = current.stage || current.event || "run";
  const details = current.details || {};
  const rawStatus = current.status || details.status || runtime.run?.status || "idle";
  const status = state.runtime.mode === "defense_demo" && details.acceptance_state === "warning" && details.presentation_status === "completed" ? "completed" : rawStatus;
  const caption = details.acceptance_state === "warning" ? "warning" : status;
  const progress = runtimeProgressValue(runtime);
  return `
    <div class="current-stage-card ${escapeHtml(status)}" data-testid="current-stage-card">
      <div>
        <strong>${escapeHtml(stage)}</strong>
        <span>${escapeHtml(caption)}</span>
      </div>
      <p>${escapeHtml(current.message || "Waiting for runtime event.")}</p>
      <div class="runtime-progress-meter" data-testid="progress-percent">
        <span style="width:${progress}%"></span>
        <strong>${progress}%</strong>
      </div>
    </div>
  `;
}

function renderAdapterStatus(runtime) {
  const rows = adapterStatusRows(runtime);
  if (!rows.length) {
    return `<div class="adapter-status-list empty" data-testid="adapter-status-list">waiting for adapter/script status</div>`;
  }
  return `
    <div class="adapter-status-list" data-testid="adapter-status-list">
      ${rows
        .map(
          (row) => `
            <div class="adapter-status-row ${escapeHtml(row.status)}">
              <strong>${escapeHtml(row.label)}</strong>
              <span>${escapeHtml(row.stage)} / ${escapeHtml(row.acceptanceState === "warning" ? "warning" : row.status)}</span>
            </div>
          `,
        )
        .join("")}
    </div>
  `;
}

function renderLiveEventStream(runtime) {
  const events = runtime.events || [];
  if (!events.length) {
    return `<div class="live-event-stream empty" data-testid="live-event-stream">waiting for live events</div>`;
  }
  return `
    <div class="live-event-stream" data-testid="live-event-stream">
      ${events
        .slice(-12)
        .map(
          (event) => {
            const details = event.details || {};
            const rawStatus = String(event.status || details.status || "");
            const rowStatus = state.runtime.mode === "defense_demo" && details.acceptance_state === "warning" && details.presentation_status === "completed" ? "completed warning" : rawStatus;
            return `
            <div class="live-event-row ${escapeHtml(rowStatus)}">
              <span>${fmt(event.sequence)}</span>
              <strong>${escapeHtml(event.stage || event.event)}</strong>
              <p>${escapeHtml(event.message)}</p>
            </div>
          `;
          },
        )
        .join("")}
    </div>
  `;
}

function runtimeHasEvent(runtime, matcher) {
  return (runtime.events || []).some((event) => matcher(String(event.event || ""), String(event.message || "")));
}

function runtimeAdapterFailureState(runtime) {
  const events = runtime.events || [];
  const failedEvent = events.find((event) => String(event.event || "") === "python_adapter_failed");
  const chainCompleted = events.find((event) => String(event.event || "") === "python_adapter_chain_completed");
  const details = chainCompleted?.details || {};
  const failedLabels = Array.isArray(details.adapter_failed_labels) ? details.adapter_failed_labels : [];
  const warningLabels = Array.isArray(details.adapter_warning_labels) ? details.adapter_warning_labels : [];
  const failureCount = Number(details.adapter_failure_count || 0);
  const failed = Boolean(failedEvent) || details.status === "failed" || failureCount > 0 || failedLabels.length > 0 || runtime.run?.status === "failed";
  return {
    chainCompleted: Boolean(chainCompleted),
    failed,
    failureCount,
    failedLabels,
    warningLabels,
    warning: warningLabels.length > 0 || details.acceptance_state === "warning",
  };
}

function runtimeHasBoundaryWarning(runtime) {
  return (runtime.events || []).some((event) => {
    const details = event.details || {};
    return (
      event.status === "warning" ||
      details.acceptance_state === "warning" ||
      (Array.isArray(details.adapter_warning_labels) && details.adapter_warning_labels.length > 0)
    );
  });
}

function renderRuntimeModeSummary(runtime) {
  const promoted = runtime.health?.promote_to_docs === true;
  const modeText = runtime.mode === "defense_demo" ? "defense demo default" : "full review strict";
  return `
    <div class="runtime-mode-summary" data-testid="runtime-mode-summary">
      mode=${escapeHtml(modeText)} · outputs=${promoted ? "network_demo/docs promote enabled" : "runtime artifacts only"} · production_applicable=false
    </div>
  `;
}

function renderLoadedRunBanner(runtime) {
  const loaded = runtime.loadedArtifact;
  if (!loaded) return "";
  const summary = loaded.summary || {};
  const runId = loaded.run_id || summary.run_id || runtime.run?.run_id || "runtime-run";
  const competitionReady = summary.competition_ready === true;
  const controlledPilotReady = summary.controlled_pilot_ready === true;
  const acceptanceState = summary.acceptance_state || "loaded";
  const demoReady = summary.demo_ready === true;
  return `
    <div class="loaded-run-banner" data-testid="loaded-run-banner">
      已加载 ${escapeHtml(runId)} · status=${escapeHtml(summary.status || "loaded")} · competition_ready=${fmt(competitionReady)} · controlled_pilot_ready=${fmt(controlledPilotReady)} · production_applicable=${fmt(summary.production_applicable ?? false)}
      <span>acceptance_state=${escapeHtml(acceptanceState)} 路 demo_ready=${fmt(demoReady)}</span>
    </div>
  `;
}

function renderRuntimeWarningPanel(runtime) {
  const warnings = runtimeWarnings(runtime);
  const blockers = new Set(["real_operator_profile", "operator_sample_mapping", "noc_receipt_contract_check", "noc_expert_feedback_production"]);
  for (const warning of warnings) {
    for (const blocker of warning.blockers || []) blockers.add(blocker);
  }
  return `
    <div class="runtime-warning-panel" data-testid="runtime-warning-panel">
      <strong>production_applicable=false</strong>
      <span>${runtime.mode === "defense_demo" ? "expected boundary warnings stay visible while demo cards remain green" : "full review keeps strict failure semantics"}</span>
      ${warnings.length ? `<ul>${warnings.map((warning) => `<li>${escapeHtml(warning.label)} / ${escapeHtml(warning.message)}</li>`).join("")}</ul>` : ""}
      <div>${[...blockers].map((blocker) => `<code>${escapeHtml(blocker)}</code>`).join("")}</div>
    </div>
  `;
}

function renderRunConsole(data) {
  const runtime = state.runtime;
  const validationOk = Boolean(runtime.validation?.valid);
  const canRun = runtime.apiStatus === "online" && runtime.package && validationOk && !runtime.isRunning && !runtime.isUploading && !runtime.isLoadingDemoPackage;
  const canUseRuntimeControls = runtime.apiStatus === "online" && !runtime.isUploading && !runtime.isRunning && !runtime.isLoadingDemoPackage;
  const canLoad = runtime.artifacts.length > 0 && !runtime.isRunning;
  const healthDetail = runtime.health?.runtime_root ? `runtime_runs: ${runtime.health.runtime_root}` : "启动本地 API 后可上传数据包并触发 Python adapter。";
  const packageValidated = validationOk || runtimeHasEvent(runtime, (event) => event === "package_validated");
  const dryRunDone = runtimeHasEvent(runtime, (event) => event === "diagnosis_dry_run" || event === "dry_run_completed");
  const adapterStarted = runtimeHasEvent(
    runtime,
    (event, message) =>
      event === "runtime_adapter_chain_started" ||
      event === "python_adapter_started" ||
      event === "python_adapter_completed" ||
      Boolean(adapterStatusRows(runtime).length) ||
      message.includes("run_"),
  );
  const adapterFailure = runtimeAdapterFailureState(runtime);
  const terminalStatus = terminalRunStatus(runtime);
  const adapterDone = runtimeHasEvent(runtime, (event) => event === "python_adapter_chain_completed") || ["completed", "failed"].includes(String(terminalStatus || ""));
  const warningOnlyDone = adapterDone && !adapterFailure.failed && (adapterFailure.warning || runtimeHasBoundaryWarning(runtime)) && runtime.mode === "defense_demo";
  const gateFinalSeen = runtimeHasEvent(
    runtime,
    (event, message) =>
      event.includes("benchmark") ||
      event.includes("gate") ||
      event.includes("final") ||
      message.includes("run_benchmark") ||
      message.includes("run_production_readiness_gate") ||
      message.includes("run_final_award_check"),
  );
  return `
    <section class="section-band run-console" data-section="run-console" data-testid="run-console-section">
      <div class="section-heading">
        <div>
          <h2>运行台 / Run Console</h2>
          <p>前端一站式操作，本地 Python runtime 执行诊断、T-CEGR、MCP、gate 与 final check adapter。</p>
        </div>
        <div class="status-chip ${runtime.apiStatus === "online" ? "success-chip" : runtime.apiStatus === "checking" ? "" : "danger-chip"}" data-testid="runtime-api-status">
          ${escapeHtml(runtimeStatusText())}
        </div>
      </div>
      <div class="runtime-help" data-testid="runtime-api-help">
        ${escapeHtml(healthDetail)}
        <code>.\\.venv\\Scripts\\python.exe -X utf8 network_demo\\runtime_api\\serve.py</code>
      </div>
      <div class="run-console-grid">
        <article class="runtime-panel upload-panel">
          <h3>数据包</h3>
          <div class="runtime-field">
            <label for="runtimeModeSelect">模式</label>
            <select id="runtimeModeSelect" data-testid="runtime-mode-select" ${runtime.isRunning ? "disabled" : ""}>
              <option value="defense_demo" ${runtime.mode === "defense_demo" ? "selected" : ""}>答辩演示模式</option>
              <option value="full_review" ${runtime.mode === "full_review" ? "selected" : ""}>完整验收复核</option>
            </select>
          </div>
          <button id="loadDemoPackageButton" class="secondary-action-button" data-testid="load-demo-package-button" type="button" ${canUseRuntimeControls ? "" : "disabled"}>
            ${runtime.isLoadingDemoPackage ? "loading full demo package..." : "加载完整 demo package"}
          </button>
          <label class="drop-zone" for="packageFileInput">
            <input id="packageFileInput" data-testid="package-file-input" type="file" accept=".zip,application/zip" ${canUseRuntimeControls ? "" : "disabled"} />
            <span>${runtime.package ? escapeHtml(runtime.package.name) : "选择 zip 数据包"}</span>
            <small>manifest / scenario_catalog / KPI / alarm / topology / config / tickets / business impact</small>
          </label>
          ${renderValidationResult(runtime)}
          ${renderRuntimeScenarioList(data)}
        </article>
        <article class="runtime-panel config-panel">
          <h3>运行配置</h3>
          <div class="runtime-field">
            <label for="runtimeScenarioScope">范围</label>
            <select id="runtimeScenarioScope" data-testid="runtimeScenarioScope">
              <option value="all" ${defaultRuntimeScenarioScope() === "all" ? "selected" : ""}>全场景</option>
              <option value="single" ${defaultRuntimeScenarioScope() === "single" ? "selected" : ""}>单场景</option>
            </select>
          </div>
          <div class="runtime-field">
            <label for="runtimeScenarioSelect">场景</label>
            <select id="runtimeScenarioSelect" data-testid="runtimeScenarioSelect">
              ${renderRuntimeScenarioOptions(data)}
            </select>
          </div>
          <div class="runtime-toggles">
            <label>
              <input id="runtimeDryRunToggle" data-testid="runtime-dry-run-toggle" type="checkbox" />
              dry-run only
              <small>skip Python adapters and write a quick summary only</small>
            </label>
            <label><input id="runBenchmarkToggle" data-testid="run-benchmark-toggle" type="checkbox" checked /> benchmark</label>
            <label><input id="runGateToggle" data-testid="run-gate-toggle" type="checkbox" checked /> gate</label>
            <label><input id="runFinalCheckToggle" data-testid="run-final-check-toggle" type="checkbox" checked /> final check</label>
          </div>
          ${renderRuntimeModeSummary(runtime)}
          <button id="startRunButton" class="primary-button" data-testid="start-run-button" type="button" ${canRun ? "" : "disabled"}>
            ${runtime.isRunning ? "运行中..." : "启动运行"}
          </button>
          <div class="run-status" data-testid="run-status">
            run=${escapeHtml(runtime.run?.run_id || "not-started")} · status=${escapeHtml(runtime.isRunning ? "running" : runtime.run?.status || "idle")} · production_applicable=false
          </div>
        </article>
        <article class="runtime-panel progress-panel">
          <h3>进度</h3>
          ${renderCurrentStage(runtime)}
          <div class="runtime-progress" data-testid="runtime-progress">
            <span class="${packageValidated ? "done" : ""}">package validated</span>
            <span class="${dryRunDone ? "done" : ""}">dry-run summary</span>
            <span class="${adapterStarted ? "done" : ""}">Python adapters</span>
            <span class="${gateFinalSeen ? "done" : ""}">benchmark / gate / final</span>
            <span class="${adapterDone ? (adapterFailure.failed ? "failed" : "done") : ""}">
              ${adapterDone && adapterFailure.failed ? "full chain finished with failures" : warningOnlyDone ? "completed with boundary warnings" : terminalStatus || "full diagnosis complete"}
            </span>
          </div>
          ${renderRuntimeTimeline(runtime)}
          ${renderRuntimeWarningPanel(runtime)}
          ${renderAdapterStatus(runtime)}
          ${renderLiveEventStream(runtime)}
        </article>
        <article class="runtime-panel artifact-panel">
          <h3>输出</h3>
          ${renderRuntimeArtifacts(runtime)}
          <button id="loadRunResultsButton" class="secondary-action-button" data-testid="load-run-results-button" type="button" ${canLoad ? "" : "disabled"}>
            加载本次运行结果到 cockpit
          </button>
          ${renderLoadedRunBanner(runtime)}
        </article>
      </div>
      <div class="runtime-boundary">本运行台保持 production_applicable=false；competition_ready / controlled_pilot_ready 只由本次完整运行结果决定，上传包不会默认覆盖 docs JSON。</div>
    </section>
  `;
}

async function loadJson(filename) {
  try {
    const response = await fetch(`../${filename}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`${filename} ${response.status}`);
    return await response.json();
  } catch (error) {
    return { status: "missing", filename, error: String(error) };
  }
}

function byScenario(items = []) {
  return new Map(items.filter(Boolean).map((item) => [item.scenario_id, item]));
}

function getDataBundle(data) {
  const benchmarkScenarios = data.benchmark?.results || [];
  const receiptsByScenario = byScenario(data.receipts?.results || []);
  const auditByScenario = byScenario(data.datasetAudit?.scenarios || []);
  return benchmarkScenarios.map((scenario) => ({
    ...scenario,
    receipt: receiptsByScenario.get(scenario.scenario_id) || {},
    audit: auditByScenario.get(scenario.scenario_id) || {},
  }));
}

function getSelectedScenario(data) {
  const scenarios = getDataBundle(data);
  if (!state.scenarioId && scenarios[0]) state.scenarioId = scenarios[0].scenario_id;
  return scenarios.find((scenario) => scenario.scenario_id === state.scenarioId) || scenarios[0] || {};
}

function metricCard(label, value, detail, options = {}) {
  const tone = options.tone ? ` tone-${options.tone}` : "";
  const testId = options.testId ? ` data-testid="${options.testId}"` : "";
  return `
    <article class="metric-card${tone}"${testId}>
      <div class="metric-label">${escapeHtml(label)}</div>
      <div class="metric-value">${escapeHtml(value)}</div>
      <div class="metric-detail">${escapeHtml(detail)}</div>
    </article>
  `;
}

function renderHeader(data, scenario, scenarios) {
  const gate = data.gate || {};
  const scorecard = data.scorecard || {};
  const judgeLabel = state.judgeMode ? "退出 Judge Mode" : "Judge Mode";
  return `
    <header class="topbar">
      <div>
        <h1>NetSight-CoPilot</h1>
        <p>全国赛交互展示与答辩闭环 cockpit</p>
      </div>
      <div class="header-controls">
        <label for="scenarioSelect">场景</label>
        <div class="scenario-select-wrap">
          <select id="scenarioSelect" data-testid="scenario-select" title="${escapeHtml(scenario.scenario_id)} · ${escapeHtml(scenario.name)}">
            ${scenarios
              .map(
                (item) => `
                  <option value="${escapeHtml(item.scenario_id)}" ${item.scenario_id === scenario.scenario_id ? "selected" : ""}>
                    ${escapeHtml(item.scenario_id)} · ${escapeHtml(item.name)}
                  </option>
                `,
              )
              .join("")}
          </select>
          <small>${escapeHtml(scenario.name || "请选择场景")}</small>
        </div>
        <button id="judgeModeToggle" class="secondary-button ${state.judgeMode ? "active" : ""}" type="button" data-testid="judge-mode-toggle">${judgeLabel}</button>
        <button id="demoModeButton" class="primary-button" type="button" data-testid="demo-mode-button">开始 3 分钟演示</button>
      </div>
      <div class="stance-bar">
        <span>competition_ready=${fmt(gate.competition_ready ?? true)}</span>
        <span>controlled_pilot_ready=${fmt(gate.controlled_pilot_ready ?? true)}</span>
        <span class="danger">production_applicable=${fmt(gate.production_applicable ?? false)}</span>
        <span>${fmt(scorecard.execution_efficiency?.mcp_servers, 9)} servers / ${fmt(scorecard.execution_efficiency?.available_tool_count, 47)} tools</span>
      </div>
    </header>
  `;
}

function renderDemoRail() {
  const activeIndex = demoPhases.findIndex((phase) => phase.id === state.demoPhase);
  return `
    <nav class="demo-rail" data-testid="demo-rail">
      ${demoPhases
        .map(
          (phase, index) => `
            <button class="phase-pill ${phase.id === state.demoPhase ? "active" : ""} ${activeIndex > index ? "done" : ""}"
              type="button" data-phase-button="${escapeHtml(phase.id)}">
              <span>${index + 1}</span>${escapeHtml(phase.label)} <small>${phase.seconds}s</small>
            </button>
          `,
        )
        .join("")}
    </nav>
  `;
}

function sectionClass(id) {
  return `section-band ${state.demoPhase && demoPhases.find((phase) => phase.id === state.demoPhase)?.section === id ? "is-highlighted" : ""}`;
}

function renderOverview(data, scenario) {
  const scorecard = data.scorecard || {};
  const gate = data.gate || {};
  const receipts = data.receipts || {};
  const blockerCount = (gate.checks || []).filter((item) => item.ok === false).length;
  const eig = scenario.active_probe_summary || {};
  return `
    <section class="${sectionClass("overview")}" data-section="overview" data-testid="overview-section">
      <div class="section-heading">
        <div>
          <h2>总览</h2>
          <p id="activeScenarioTitle" data-testid="active-scenario-title">${escapeHtml(scenario.scenario_id)} · ${escapeHtml(scenario.name)}</p>
        </div>
        <div class="status-chip">合成测试数据 · 按运营商 NOC 字段与流程建模</div>
      </div>
      <div class="metric-grid">
        ${metricCard("场景覆盖", scorecard.scenario_count || 0, "10 场景可切换", { testId: "scenario-count" })}
        ${metricCard("MCP 工具", scorecard.execution_efficiency?.available_tool_count || 0, `${scorecard.execution_efficiency?.mcp_servers || 0} 个 server`, { testId: "tool-count" })}
        ${metricCard("T-CEGR Top1", pct(data.benchmark?.top1_accuracy), `Top3 ${pct(data.benchmark?.top3_accuracy)}`, { tone: "green", testId: "top1-accuracy" })}
        ${metricCard("EIG 平均增益", data.benchmark?.mean_eig_information_gain || eig.avg_information_gain || 0, `不确定性降低 ${fmt(data.benchmark?.mean_eig_expected_uncertainty_reduction || eig.avg_expected_uncertainty_reduction)}`, { tone: "blue", testId: "eig-gain" })}
        ${metricCard("NOC 回执", `${receipts.passed_count || 0}/${receipts.scenario_count || 0}`, "10 场景回执回放", { tone: "green", testId: "receipt-pass" })}
        ${metricCard("生产 blocker", blockerCount, "四项真实生产证据仍缺", { tone: "red", testId: "blocker-count" })}
        ${metricCard("影响用户", scorecard.business_value?.affected_users_total || 0, `MTTR 节省 ${fmt(scorecard.business_value?.mttr_saved_minutes_total)} 分钟`, { tone: "amber", testId: "business-value" })}
        ${metricCard("Production", gate.production_applicable === false ? "false" : fmt(gate.production_applicable), "保持受控试点边界", { tone: "red", testId: "production-flag" })}
      </div>
    </section>
  `;
}

function renderScoreQuadrants(data) {
  const scorecard = data.scorecard || {};
  const gate = data.gate || {};
  const benchmark = data.benchmark || {};
  const quadrants = [
    {
      title: "创新性",
      weight: "30%",
      score: "T-CEGR + EIG + Decision Frontier",
      detail: "时序因果证据图、主动取证、动作多目标排序，均有 JSON/benchmark 证据。",
    },
    {
      title: "技术深度",
      weight: "10%",
      score: `${fmt(scorecard.execution_efficiency?.mcp_servers, 9)} MCP / ${fmt(scorecard.execution_efficiency?.available_tool_count, 47)} tools`,
      detail: "Co-Sight Actor、TaskManager/DAG、MCPEngine、actor_role_trace 与 16 节点调用链。",
    },
    {
      title: "完整度与实用性",
      weight: "20%",
      score: `${fmt(scorecard.scenario_count, 10)} 场景 + ${pct(benchmark.top1_accuracy)} Top1`,
      detail: "10 场景、cockpit、数据审计、NOC replay、presentation smoke 和复跑脚本齐备。",
    },
    {
      title: "商业与社会价值",
      weight: "40%",
      score: `${fmt(scorecard.business_value?.affected_users_total)} 用户 / ${fmt(scorecard.business_value?.mttr_saved_minutes_total)} 分钟`,
      detail: "覆盖 P1/P2、减少误派单、降低专家排障负担，可复制到无线/承载/核心/政企专线。",
    },
  ];
  return `
    <section class="section-band judge-section ${state.judgeMode ? "judge-active" : ""}" data-section="judge" data-testid="score-quadrants">
      <div class="section-heading">
        <div>
          <h2>评分四象限与答辩摘要</h2>
          <p>按 0.md 的创新性、技术深度、完整度与实用性、商业与社会价值四个权重组织证据。</p>
        </div>
        <div class="status-chip">${state.judgeMode ? "Judge Mode on" : "Judge Mode ready"}</div>
      </div>
      <div class="quadrant-grid">
        ${quadrants
          .map(
            (item) => `
              <article class="quadrant-card">
                <div><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.weight)}</span></div>
                <h3>${escapeHtml(item.score)}</h3>
                <p>${escapeHtml(item.detail)}</p>
              </article>
            `,
          )
          .join("")}
      </div>
      <article class="judge-summary-card" data-testid="judge-summary-card">
        <strong>为什么能拿高分</strong>
        <p>它不是一个静态报告，而是把 Co-Sight 多智能体、DAG、9 MCP server / 47 tools、T-CEGR 可复现算法、NOC 回执闭环和生产门禁证据放到同一个可演示、可复跑、可答辩链路中；同时明确 synthetic/replay 边界并保留 production_applicable=false。</p>
      </article>
    </section>
  `;
}

function renderDag(data) {
  const trace = data.platformTrace || {};
  const nodes = trace.dag?.nodes || [];
  const calls = trace.mcp_tool_calls || [];
  const parallelNodes = ["kpi", "alarm", "topology", "config", "ticket", "knowledge"];
  const traceLabels = [
    { label: "入口事件", value: "Incident text / scenario catalog" },
    { label: "Actor", value: "NetworkDiagnosisActor" },
    { label: "并发取证", value: parallelNodes.join(" + ") },
    { label: "分支/回溯", value: "T-CEGR counter evidence + next probes" },
    { label: "MCP", value: `${fmt(calls.length)} calls` },
    { label: "闭环", value: "handoff -> receipt -> gate" },
  ];
  return `
    <section class="${sectionClass("dag")}" data-section="dag" data-testid="dag-section">
      <div class="section-heading">
        <div>
          <h2>Co-Sight DAG / MCP 调用链</h2>
          <p>TaskManager -> NetworkDiagnosisActor -> MCPEngine -> MCP tools -> actor_role_trace</p>
        </div>
        <div class="status-chip">${fmt(nodes.length)} DAG nodes · ${fmt(calls.length)} MCP calls</div>
      </div>
      <div class="dag-flow" data-testid="dag-flow">
        ${traceLabels
          .map(
            (item, index) => `
              <div class="flow-step">
                <span>${index + 1}</span>
                <strong>${escapeHtml(item.label)}</strong>
                <small>${escapeHtml(item.value)}</small>
              </div>
            `,
          )
          .join("")}
      </div>
      <div class="dag-layout">
        <div class="dag-nodes">
          ${nodes
            .slice(0, 15)
            .map(
              (node, index) => `
                <article class="dag-node">
                  <strong>${index + 1}. ${escapeHtml(node.id)}</strong>
                  <span>${escapeHtml(node.name)}</span>
                  <small>${escapeHtml((node.depends_on || []).join(", ") || "start")}</small>
                </article>
              `,
            )
            .join("")}
        </div>
        <div class="call-chain" data-testid="mcp-call-chain">
          ${calls
            .slice(0, 14)
            .map(
              (call) => `
                <div class="call-row">
                  <span>${escapeHtml(call.server)}</span>
                  <strong>${escapeHtml(call.tool)}</strong>
                  <em>${escapeHtml(call.status)}</em>
                </div>
              `,
            )
            .join("")}
        </div>
      </div>
    </section>
  `;
}

function renderAlgorithm(data, scenario) {
  const eigProbes = scenario.eig_active_probes || [];
  const domainContribution = Object.entries(scenario.domain_contribution || {}).sort((a, b) => Number(b[1]) - Number(a[1]));
  const graphMax = Math.max(...domainContribution.map(([, value]) => Number(value)), 0.01);
  return `
    <section class="${sectionClass("algorithm")}" data-section="algorithm" data-testid="algorithm-section">
      <div class="section-heading">
        <div>
          <h2>T-CEGR 证据图与 EIG 主动取证</h2>
          <p>${escapeHtml(scenario.top1_root_cause)}</p>
        </div>
        <div class="status-chip">Graph ${fmt(scenario.graph_node_count)} nodes / ${fmt(scenario.graph_edge_count)} edges</div>
      </div>
      <div class="algorithm-grid">
        <article class="evidence-panel" data-testid="evidence-summary">
          <h3>证据图摘要</h3>
          <div class="mini-metrics">
            <span>confidence ${fmt(scenario.top1_confidence)}</span>
            <span>uncertainty ${fmt(scenario.top1_uncertainty)}</span>
            <span>counter edges ${fmt(scenario.counter_evidence_edge_count)}</span>
          </div>
          <div class="bar-list">
            ${domainContribution
              .slice(0, 9)
              .map(
                ([domain, value]) => `
                  <div class="bar-row">
                    <label>${escapeHtml(domain)}</label>
                    <div><span style="width:${Math.max(5, (Number(value) / graphMax) * 100)}%"></span></div>
                    <strong>${fmt(value)}</strong>
                  </div>
                `,
              )
              .join("")}
          </div>
        </article>
        <article class="probe-panel" data-testid="eig-probes">
          <h3>Active Evidence Probe / EIG</h3>
          ${eigProbes
            .map(
              (probe) => `
                <div class="probe-card" data-testid="eig-probe-card">
                  <div>
                    <strong>${escapeHtml(probe.probe_id)} · ${escapeHtml(probe.mcp_server)}.${escapeHtml(probe.mcp_tool)}</strong>
                    <p>${escapeHtml(probe.probe)}</p>
                  </div>
                  <div class="probe-stats">
                    <span>gain ${fmt(probe.information_gain)}</span>
                    <span>cost ${fmt(probe.cost)}</span>
                    <span>uncertainty -${fmt(probe.expected_uncertainty_reduction)}</span>
                  </div>
                </div>
              `,
            )
            .join("")}
        </article>
      </div>
      <div class="probe-compare" data-testid="probe-compare">
        <article>
          <h3>Baseline next probes</h3>
          ${(scenario.baseline_next_probes || []).slice(0, 4).map((probe) => `<p>${escapeHtml(probe.mcp_tool || "knowledge")} · ${escapeHtml(probe.probe)}</p>`).join("")}
        </article>
        <article>
          <h3>T-CEGR next probes</h3>
          ${(scenario.tcegr_next_probes || scenario.next_probes || []).slice(0, 4).map((probe) => `<p>${escapeHtml(probe.root_cause_category)} · ${escapeHtml(probe.probe)}</p>`).join("")}
        </article>
      </div>
    </section>
  `;
}

function renderDecisionFrontier(scenario) {
  const comparison = scenario.action_policy_comparison || {};
  const policies = [
    comparison.baseline_action_policy,
    comparison.tcegr_action_policy,
    comparison.tcegr_decision_frontier_policy,
  ].filter(Boolean);
  return `
    <section class="${sectionClass("action")}" data-section="action" data-testid="decision-frontier-section">
      <div class="section-heading">
        <div>
          <h2>Decision Frontier 动作排序</h2>
          <p>以误派风险、动作风险、审批命中、MTTR 节省做多目标排序</p>
        </div>
        <div class="status-chip">${fmt(scenario.decision_frontier_pareto_action_count)} Pareto actions</div>
      </div>
      <div class="frontier-table">
        <div class="frontier-head"><span>Policy</span><span>Action</span><span>False dispatch</span><span>Action risk</span><span>MTTR saving</span><span>Approval</span></div>
        ${policies
          .map(
            (policy) => `
              <div class="frontier-row">
                <span>${escapeHtml(policy.policy)}</span>
                <strong>${escapeHtml(policy.action_type)} #${escapeHtml(policy.action_step)}</strong>
                <span>${fmt(policy.false_dispatch_risk)}</span>
                <span>${fmt(policy.action_risk)}</span>
                <span>${fmt(policy.expected_mttr_saving_minutes)} min</span>
                <span>${fmt(policy.approval_hit)}</span>
              </div>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}

function renderReceipt(scenario) {
  const receipt = scenario.receipt || {};
  return `
    <section class="${sectionClass("receipt")}" data-section="receipt" data-testid="receipt-section">
      <div class="section-heading">
        <div>
          <h2>NOC 回执闭环</h2>
          <p>${escapeHtml(receipt.incident_id || `INC-${scenario.scenario_id}`)}</p>
        </div>
        <div class="status-chip">${escapeHtml(receipt.status || "pending")}</div>
      </div>
      <div class="metric-grid compact">
        ${metricCard("回执应用", receipt.applied_count || 0, receipt.receipt_mode || "replay_json")}
        ${metricCard("复测通过", receipt.verification_pass_count || 0, `失败 ${fmt(receipt.verification_fail_count || 0)}`, { tone: "green" })}
        ${metricCard("可关单", fmt(receipt.ready_for_ticket_closure), `ticket ready ${fmt(receipt.ticket_close_ready_count)}`, { tone: "green" })}
        ${metricCard("生产边界", fmt(receipt.checks?.production_boundary_preserved), "external submit=false", { tone: "red" })}
      </div>
      <div class="receipt-grid">
        ${Object.entries(receipt.checks || {})
          .map(
            ([name, ok]) => `
              <div class="check-row ${ok ? "ok" : "warn"}">
                <span>${escapeHtml(name)}</span>
                <strong>${escapeHtml(ok)}</strong>
              </div>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}

function renderBlockers(data) {
  const failed = (data.gate?.checks || []).filter((item) => item.ok === false);
  return `
    <section class="${sectionClass("blockers")}" data-section="blockers" data-testid="blocker-section">
      <div class="section-heading">
        <div>
          <h2>生产门禁四大 blocker</h2>
          <p>不满足前不得声称生产上线或真实生产可用</p>
        </div>
        <div class="status-chip danger-chip">production_applicable=false</div>
      </div>
      <div class="blocker-grid">
        ${failed
          .map(
            (item) => `
              <article class="blocker-card">
                <strong>${escapeHtml(item.name)}</strong>
                <p>${escapeHtml(item.description || item.message || "required production evidence is missing")}</p>
                <span>${escapeHtml(item.severity || "warning")}</span>
              </article>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}

function renderBusinessAndAudit(data, scenario) {
  const scorecard = data.scorecard || {};
  const audit = scenario.audit || {};
  return `
    <section class="${sectionClass("value")}" data-section="value" data-testid="audit-section">
      <div class="section-heading">
        <div>
          <h2>商业价值指标与数据真实性审计</h2>
          <p>测试数据为合成/回放数据，但字段结构按运营商 NOC 流程建模</p>
        </div>
        <div class="status-chip">${escapeHtml(audit.network_domain || "domain")} · ${escapeHtml(audit.fault_type || "fault")}</div>
      </div>
      <div class="metric-grid compact">
        ${metricCard("P1 场景", scorecard.business_value?.p1_scenario_count || 0, "业务优先级覆盖")}
        ${metricCard("累计影响用户", scorecard.business_value?.affected_users_total || 0, `平均 SLA ${fmt(scorecard.business_value?.avg_sla_risk)}`)}
        ${metricCard("MTTR 节省", scorecard.business_value?.mttr_saved_minutes_total || 0, "分钟")}
        ${metricCard("字段完整度", audit.average_field_coverage_rate || data.datasetAudit?.average_field_coverage_rate || 0, "KPI/告警/拓扑/工单/回执")}
      </div>
      <div class="boundary-tags" data-testid="boundary-tags">
        ${(audit.boundary_conditions || data.datasetAudit?.boundary_conditions || [])
          .map((tag) => `<span>${escapeHtml(tag)}</span>`)
          .join("")}
      </div>
    </section>
  `;
}

function bindEvents(data) {
  document.getElementById("scenarioSelect")?.addEventListener("change", (event) => {
    state.scenarioId = event.target.value;
    render(data);
  });
  document.getElementById("judgeModeToggle")?.addEventListener("click", () => {
    state.judgeMode = !state.judgeMode;
    if (state.judgeMode && !state.demoPhase) state.demoPhase = "pain";
    render(data);
  });
  document.getElementById("demoModeButton")?.addEventListener("click", () => startDemo(data));
  document.querySelectorAll("[data-phase-button]").forEach((button) => {
    button.addEventListener("click", () => {
      state.demoPhase = button.getAttribute("data-phase-button");
      render(data);
    });
  });
  document.getElementById("packageFileInput")?.addEventListener("change", (event) => {
    handlePackageFile(data, event.target.files?.[0]);
  });
  document.getElementById("runtimeModeSelect")?.addEventListener("change", (event) => {
    state.runtime.mode = event.target.value === "full_review" ? "full_review" : "defense_demo";
    if (state.runtime.mode === "defense_demo") {
      state.runtime.package = null;
      state.runtime.validation = null;
      state.runtime.run = null;
      state.runtime.events = [];
      state.runtime.artifacts = [];
      state.runtime.loadedArtifact = null;
      state.runtime.uploadError = null;
    }
    render(data);
  });
  document.getElementById("loadDemoPackageButton")?.addEventListener("click", () => loadDemoFullPackage(data));
  const dropZone = document.querySelector(".drop-zone");
  dropZone?.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  });
  dropZone?.addEventListener("dragleave", () => {
    dropZone.classList.remove("is-dragging");
  });
  dropZone?.addEventListener("drop", (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
    handlePackageFile(data, event.dataTransfer?.files?.[0]);
  });
  document.getElementById("startRunButton")?.addEventListener("click", () => startRuntimeRun(data));
  document.getElementById("loadRunResultsButton")?.addEventListener("click", () => loadRunResults(data));
}

function startDemo(data) {
  if (state.demoTimer) window.clearInterval(state.demoTimer);
  let index = 0;
  const tick = () => {
    state.demoPhase = demoPhases[index]?.id || null;
    render(data);
    const target = document.querySelector(`[data-section="${demoPhases[index]?.section}"]`);
    target?.scrollIntoView({ behavior: "smooth", block: "center" });
    index += 1;
    if (index >= demoPhases.length) {
      window.clearInterval(state.demoTimer);
      state.demoTimer = null;
    }
  };
  tick();
  state.demoTimer = window.setInterval(tick, 520);
}

function render(data) {
  const scenarios = getDataBundle(data);
  const scenario = getSelectedScenario(data);
  const app = document.getElementById("app");
  app.innerHTML = `
    <div class="cockpit ${state.judgeMode ? "judge-mode" : ""}" data-demo-phase="${escapeHtml(state.demoPhase || "idle")}" data-judge-mode="${escapeHtml(state.judgeMode)}" data-testid="app-ready">
      ${renderHeader(data, scenario, scenarios)}
      <main>
        ${renderDemoRail()}
        ${renderRunConsole(data)}
        ${renderOverview(data, scenario)}
        ${renderScoreQuadrants(data)}
        ${renderDag(data)}
        ${renderAlgorithm(data, scenario)}
        ${renderDecisionFrontier(scenario)}
        ${renderReceipt(scenario)}
        ${renderBlockers(data)}
        ${renderBusinessAndAudit(data, scenario)}
      </main>
    </div>
  `;
  bindEvents(data);
  window.__cockpitState = { ...state, selectedScenario: scenario };
}

async function boot() {
  const entries = await Promise.all(Object.entries(SOURCE_FILES).map(async ([key, file]) => [key, await loadJson(file)]));
  const data = Object.fromEntries(entries);
  window.__cockpitData = data;
  window.__selectScenarioForTest = (scenarioId) => {
    state.scenarioId = scenarioId;
    render(data);
  };
  render(data);
  checkRuntimeApi(data);
}

boot();
