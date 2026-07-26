import { expect, test } from "@playwright/test";

const sourceFiles = [
  "../competition_demo_report.json",
  "../scorecard.json",
  "../platform_demo_entry_trace.json",
  "../tcegr_algorithm_benchmark.json",
  "../production_readiness_gate.json",
  "../noc_receipt_multi_scenario_smoke.json",
  "../dataset_realism_audit.json",
];

const stageEvents = [
  stageEvent(1, "package_validation", "completed", "Input package validated."),
  stageEvent(2, "diagnosis", "completed", "run_competition_demo.py", "run_competition_demo"),
  stageEvent(3, "tcegr", "completed", "run_tcegr_algorithm_benchmark.py", "run_tcegr_algorithm_benchmark"),
  stageEvent(4, "benchmark", "completed", "run_benchmark.py", "run_benchmark"),
  stageEvent(5, "dataset_audit", "completed", "run_dataset_realism_audit.py", "run_dataset_realism_audit"),
  stageEvent(6, "production_gate", "completed", "run_production_readiness_gate.py", "run_production_readiness_gate"),
  stageEvent(7, "final_award_check", "completed", "run_final_award_check.py", "run_final_award_check"),
  stageEvent(8, "artifact_packaging", "completed", "Runtime artifacts are packaged."),
  stageEvent(9, "completed", "completed", "Run completed successfully."),
];

function stageEvent(sequence, stage, status, message, label = null) {
  return {
    sequence,
    event: stage,
    stage,
    status,
    message,
    details: {
      stage,
      status,
      ...(label ? { label } : {}),
    },
  };
}

function collectConsoleIssues(page) {
  const consoleIssues = [];
  page.on("console", (message) => {
    if (["error", "warning"].includes(message.type())) {
      consoleIssues.push(`${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));
  return consoleIssues;
}

async function mockRuntimeHealth(page) {
  await page.route("http://127.0.0.1:8765/health", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        status: "ok",
        runtime_root: "D:/tmp/Co-Sight-Co-Sight-Claw/network_demo/runtime_runs",
        promote_to_docs: false,
        production_applicable: false,
      }),
    }),
  );
}

async function mockPackageUpload(page, { packageId = "pkg-mock-001", scenarioCount = 10, scenarioId = "CASE-MOCK-001", packageName = "input1-full-10-scenarios.zip" } = {}) {
  const scenarios = [
    { scenario_id: scenarioId, name: "Mock package scenario" },
    { scenario_id: "CASE-MOCK-002", name: "Second mock package scenario" },
  ].slice(0, Math.max(1, Math.min(2, scenarioCount)));
  await page.route("http://127.0.0.1:8765/packages/upload", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        package: {
          package_id: packageId,
          name: packageName,
          valid: true,
          scenario_count: scenarioCount,
          scenarios,
        },
        validation: {
          valid: true,
          scenario_count: scenarioCount,
          errors: [],
          warnings: [],
          manifest: { production_applicable: false, data_boundary: "synthetic_or_sanitized_replay" },
          production_applicable: false,
          scenarios,
        },
      }),
    }),
  );
}

async function mockDemoFullPackage(page, { packageId = "pkg-defense-full-demo-001", scenarioCount = 10, scenarioId = "CASE-5G-SPEED-DROP-001" } = {}) {
  const scenarios = [
    { scenario_id: scenarioId, name: "Defense demo scenario" },
    { scenario_id: "CASE-UPF-LATENCY-007", name: "UPF latency scenario" },
  ];
  await page.route("http://127.0.0.1:8765/packages/demo-full", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        package: {
          package_id: packageId,
          name: "内置完整答辩 demo package",
          valid: true,
          scenario_count: scenarioCount,
          scenarios,
        },
        validation: {
          valid: true,
          scenario_count: scenarioCount,
          errors: [],
          warnings: [],
          manifest: {
            package_id: "pkg-netsight-defense-full-demo",
            production_applicable: false,
            data_boundary: "synthetic_or_sanitized_replay",
          },
          production_applicable: false,
          scenarios,
        },
        zip_path: "D:/tmp/cosight_network_demo_publish/network_demo/runtime_runs/_packages/pkg-defense-full-demo-001/pkg-netsight-defense-full-demo.zip",
        production_applicable: false,
      }),
    }),
  );
}

async function uploadMockPackage(page, name = "input1-full-10-scenarios.zip") {
  await page.getByTestId("package-file-input").setInputFiles({
    name,
    mimeType: "application/zip",
    buffer: Buffer.from("mock zip bytes"),
  });
}

async function mockSuccessfulRun(page) {
  let runPayload = null;
  let eventPollCount = 0;
  let artifactPollCount = 0;
  await page.route("http://127.0.0.1:8765/runs", async (route) => {
    runPayload = route.request().postDataJSON();
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-mock-001",
        package_id: "pkg-mock-001",
        status: "running",
        production_applicable: false,
        events_url: "/runs/run-mock-001/events",
        artifacts_url: "/runs/run-mock-001/artifacts",
        config: runPayload,
      }),
    });
  });
  await page.route("http://127.0.0.1:8765/runs/run-mock-001", (route) => {
    const terminal = eventPollCount >= stageEvents.length;
    return route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-mock-001",
        package_id: "pkg-mock-001",
        status: terminal ? "completed" : "running",
        production_applicable: false,
        events_url: "/runs/run-mock-001/events",
        artifacts_url: "/runs/run-mock-001/artifacts",
        config: runPayload,
      }),
    });
  });
  await page.route("http://127.0.0.1:8765/runs/run-mock-001/events", (route) => {
    eventPollCount += 1;
    return route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-mock-001",
        events: stageEvents.slice(0, Math.min(eventPollCount, stageEvents.length)),
      }),
    });
  });
  await page.route("http://127.0.0.1:8765/runs/run-mock-001/artifacts", (route) => {
    artifactPollCount += 1;
    const artifacts = [
      { artifact_id: "artifact-stdout", run_id: "run-mock-001", name: "adapter_run_competition_demo.stdout.log", content_type: "text/plain", size_bytes: 256 },
      { artifact_id: "artifact-benchmark", run_id: "run-mock-001", name: "benchmark_report.json", content_type: "application/json", size_bytes: 512 },
      { artifact_id: "artifact-gate", run_id: "run-mock-001", name: "production_readiness_gate.json", content_type: "application/json", size_bytes: 512 },
      { artifact_id: "artifact-final", run_id: "run-mock-001", name: "final_award_check.json", content_type: "application/json", size_bytes: 512 },
      { artifact_id: "artifact-summary", run_id: "run-mock-001", name: "run_summary.json", content_type: "application/json", size_bytes: 512 },
    ].slice(0, Math.min(Math.max(1, artifactPollCount), 5));
    return route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ run_id: "run-mock-001", artifacts }),
    });
  });
  await page.route("http://127.0.0.1:8765/artifacts/artifact-summary", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        artifact_id: "artifact-summary",
        run_id: "run-mock-001",
        name: "run_summary.json",
        summary: {
          status: "completed",
          scenario_count: 10,
          production_applicable: false,
          competition_ready: true,
          controlled_pilot_ready: true,
        },
      }),
    }),
  );
  return () => runPayload;
}

async function mockWarningDemoRun(page) {
  const warningEvents = [
    stageEvent(1, "package_validation", "completed", "Input package validated."),
    stageEvent(2, "diagnosis", "completed", "run_competition_demo.py", "run_competition_demo"),
    stageEvent(3, "tcegr", "completed", "run_tcegr_algorithm_benchmark.py", "run_tcegr_algorithm_benchmark"),
    stageEvent(4, "benchmark", "completed", "run_benchmark.py", "run_benchmark"),
    stageEvent(5, "dataset_audit", "completed", "run_dataset_realism_audit.py", "run_dataset_realism_audit"),
    {
      ...stageEvent(6, "production_gate", "warning", "Expected production evidence boundary preserved.", "run_production_readiness_gate"),
      details: {
        label: "run_production_readiness_gate",
        acceptance_state: "warning",
        presentation_status: "completed",
        boundary_blockers: ["real_operator_profile", "operator_sample_mapping", "noc_receipt_contract_check", "noc_expert_feedback_production"],
      },
    },
    {
      ...stageEvent(7, "final_award_check", "warning", "Competition ready; production boundary remains false.", "run_final_award_check"),
      details: {
        label: "run_final_award_check",
        acceptance_state: "warning",
        presentation_status: "completed",
        boundary_blockers: ["real_operator_profile", "operator_sample_mapping", "noc_receipt_contract_check", "noc_expert_feedback_production"],
      },
    },
    stageEvent(8, "artifact_packaging", "completed", "Runtime artifacts are packaged."),
    {
      sequence: 9,
      event: "completed",
      stage: "completed",
      status: "completed",
      message: "Run completed with expected production-boundary warnings.",
      details: {
        status: "completed",
        acceptance_state: "warning",
        adapter_warning_labels: ["run_production_readiness_gate", "run_final_award_check"],
        boundary_blockers: ["real_operator_profile", "operator_sample_mapping", "noc_receipt_contract_check", "noc_expert_feedback_production"],
      },
    },
  ];
  let runPayload = null;
  await page.route("http://127.0.0.1:8765/runs", async (route) => {
    runPayload = route.request().postDataJSON();
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-warning-demo-001",
        package_id: "pkg-defense-full-demo-001",
        status: "running",
        production_applicable: false,
        config: runPayload,
      }),
    });
  });
  await page.route("http://127.0.0.1:8765/runs/run-warning-demo-001", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-warning-demo-001",
        package_id: "pkg-defense-full-demo-001",
        status: "completed",
        production_applicable: false,
        acceptance_state: "warning",
        demo_ready: true,
        config: runPayload,
      }),
    }),
  );
  await page.route("http://127.0.0.1:8765/runs/run-warning-demo-001/events", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ run_id: "run-warning-demo-001", events: warningEvents }),
    }),
  );
  await page.route("http://127.0.0.1:8765/runs/run-warning-demo-001/artifacts", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-warning-demo-001",
        artifacts: [
          { artifact_id: "artifact-warning-summary", run_id: "run-warning-demo-001", name: "run_summary.json", content_type: "application/json", size_bytes: 768 },
          { artifact_id: "artifact-warning-gate", run_id: "run-warning-demo-001", name: "production_readiness_gate.json", content_type: "application/json", size_bytes: 512 },
          { artifact_id: "artifact-warning-final", run_id: "run-warning-demo-001", name: "final_award_check.json", content_type: "application/json", size_bytes: 512 },
        ],
      }),
    }),
  );
  await page.route("http://127.0.0.1:8765/artifacts/artifact-warning-summary", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        artifact_id: "artifact-warning-summary",
        run_id: "run-warning-demo-001",
        name: "run_summary.json",
        summary: {
          status: "completed",
          acceptance_state: "warning",
          demo_ready: true,
          adapter_warning_labels: ["run_production_readiness_gate", "run_final_award_check"],
          boundary_blockers: ["real_operator_profile", "operator_sample_mapping", "noc_receipt_contract_check", "noc_expert_feedback_production"],
          scenario_count: 10,
          production_applicable: false,
          competition_ready: true,
          controlled_pilot_ready: true,
        },
      }),
    }),
  );
  return () => runPayload;
}

async function mockFailedRun(page) {
  const failedEvents = stageEvents.map((item) =>
    item.stage === "benchmark"
      ? stageEvent(item.sequence, "benchmark", "failed", "run_benchmark.py failed", "run_benchmark")
      : item,
  );
  failedEvents[failedEvents.length - 1] = {
    sequence: 9,
    event: "failed",
    stage: "failed",
    status: "failed",
    message: "Run completed with adapter failures.",
    details: {
      stage: "failed",
      status: "failed",
      adapter_failed_labels: ["run_benchmark"],
      failed_stages: ["benchmark"],
    },
  };
  let runPayload = null;
  await page.route("http://127.0.0.1:8765/runs", async (route) => {
    runPayload = route.request().postDataJSON();
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-failed-chain-001",
        package_id: "pkg-failed-chain-001",
        status: "running",
        production_applicable: false,
        events_url: "/runs/run-failed-chain-001/events",
        artifacts_url: "/runs/run-failed-chain-001/artifacts",
        config: runPayload,
      }),
    });
  });
  await page.route("http://127.0.0.1:8765/runs/run-failed-chain-001", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-failed-chain-001",
        package_id: "pkg-failed-chain-001",
        status: "failed",
        production_applicable: false,
        config: runPayload,
      }),
    }),
  );
  await page.route("http://127.0.0.1:8765/runs/run-failed-chain-001/events", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ run_id: "run-failed-chain-001", events: failedEvents }),
    }),
  );
  await page.route("http://127.0.0.1:8765/runs/run-failed-chain-001/artifacts", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        run_id: "run-failed-chain-001",
        artifacts: [
          { artifact_id: "artifact-failed-summary", run_id: "run-failed-chain-001", name: "run_summary.json", content_type: "application/json", size_bytes: 768 },
          { artifact_id: "artifact-benchmark-stderr", run_id: "run-failed-chain-001", name: "adapter_run_benchmark.stderr.log", content_type: "text/plain", size_bytes: 467 },
          { artifact_id: "artifact-gate-stdout", run_id: "run-failed-chain-001", name: "adapter_run_production_readiness_gate.stdout.log", content_type: "text/plain", size_bytes: 2048 },
          { artifact_id: "artifact-final-stdout", run_id: "run-failed-chain-001", name: "adapter_run_final_award_check.stdout.log", content_type: "text/plain", size_bytes: 1024 },
          { artifact_id: "artifact-gate", run_id: "run-failed-chain-001", name: "production_readiness_gate.json", content_type: "application/json", size_bytes: 512 },
          { artifact_id: "artifact-final", run_id: "run-failed-chain-001", name: "final_award_check.json", content_type: "application/json", size_bytes: 512 },
        ],
      }),
    }),
  );
  await page.route("http://127.0.0.1:8765/artifacts/artifact-failed-summary", (route) =>
    route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        artifact_id: "artifact-failed-summary",
        run_id: "run-failed-chain-001",
        name: "run_summary.json",
        summary: {
          status: "failed",
          adapter_total_count: 6,
          adapter_success_count: 5,
          adapter_failure_count: 1,
          adapter_failed_labels: ["run_benchmark"],
          scenario_count: 10,
          production_applicable: false,
          competition_ready: false,
          controlled_pilot_ready: false,
        },
      }),
    }),
  );
  return () => runPayload;
}

test.describe("NetSight competition cockpit", () => {
  test("loads, switches scenarios, supports Judge Mode, and matches source JSON", async ({ page, request }) => {
    const consoleIssues = collectConsoleIssues(page);
    const [scorecard, benchmark, gate, receipts, trace, datasetAudit] = await Promise.all([
      request.get("../scorecard.json").then((response) => response.json()),
      request.get("../tcegr_algorithm_benchmark.json").then((response) => response.json()),
      request.get("../production_readiness_gate.json").then((response) => response.json()),
      request.get("../noc_receipt_multi_scenario_smoke.json").then((response) => response.json()),
      request.get("../platform_demo_entry_trace.json").then((response) => response.json()),
      request.get("../dataset_realism_audit.json").then((response) => response.json()),
    ]);

    await page.goto("./");
    await expect(page).toHaveTitle(/NetSight-CoPilot Competition Cockpit/);
    await expect(page.getByTestId("app-ready")).toBeVisible();
    await expect(page.getByText("NetSight-CoPilot")).toBeVisible();
    await expect(page.getByTestId("judge-mode-toggle")).toBeVisible();
    await expect(page.getByTestId("demo-rail").getByRole("button")).toHaveCount(8);

    for (const file of sourceFiles) {
      const status = await page.evaluate(async (path) => {
        const response = await fetch(path, { cache: "no-store" });
        return response.status;
      }, file);
      expect(status, `${file} should be fetchable`).toBe(200);
    }

    const selector = page.getByTestId("scenario-select");
    await expect(selector).toBeVisible();
    await expect(selector.locator("option")).toHaveCount(10);
    for (const scenario of benchmark.results) {
      await selector.selectOption(scenario.scenario_id);
      await expect(page.getByTestId("active-scenario-title")).toContainText(scenario.scenario_id);
      await expect(page.getByTestId("active-scenario-title")).toContainText(scenario.name);
    }
    await expect(page.getByTestId("scenario-count")).toContainText(String(scorecard.scenario_count));
    await expect(page.getByTestId("tool-count")).toContainText(String(scorecard.execution_efficiency.available_tool_count));
    await expect(page.getByTestId("receipt-pass")).toContainText(`${receipts.passed_count}/${receipts.scenario_count}`);
    await expect(page.getByTestId("production-flag")).toContainText(String(gate.production_applicable));
    await expect(page.getByTestId("mcp-call-chain")).toContainText(trace.mcp_tool_calls[0].tool);
    await expect(page.getByTestId("audit-section")).toContainText(String(datasetAudit.average_field_coverage_rate));
    await expect(page.getByTestId("boundary-tags")).toContainText(datasetAudit.scenarios[0].boundary_conditions[0]);

    const secondScenario = benchmark.results[1];
    await selector.selectOption(secondScenario.scenario_id);
    await expect(page.getByTestId("active-scenario-title")).toContainText(secondScenario.scenario_id);
    const state = await page.evaluate(() => window.__cockpitState);
    expect(state.selectedScenario.scenario_id).toBe(secondScenario.scenario_id);

    await page.getByTestId("judge-mode-toggle").click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-judge-mode", "true");
    await page.getByTestId("demo-mode-button").click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-demo-phase", "pain");
    await page.locator('[data-phase-button="tcegr"]').click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-demo-phase", "tcegr");
    await expect(page.getByTestId("algorithm-section")).toHaveClass(/is-highlighted/);
    await page.locator('[data-phase-button="boundary"]').click();
    await expect(page.getByTestId("blocker-section")).toHaveClass(/is-highlighted/);
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("renders mobile without horizontal overflow and keeps core runtime controls visible", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("./");
    await expect(page.getByTestId("scenario-select")).toBeVisible();
    await expect(page.getByTestId("demo-mode-button")).toBeVisible();
    await expect(page.getByTestId("judge-mode-toggle")).toBeVisible();
    await expect(page.getByTestId("run-console-section")).toBeVisible();
    await expect(page.getByTestId("package-file-input")).toBeVisible();
    await expect(page.getByTestId("start-run-button")).toBeVisible();
    await expect(page.getByTestId("runtime-timeline")).toBeVisible();
    await expect(page.getByTestId("current-stage-card")).toBeVisible();
    await expect(page.getByTestId("progress-percent")).toBeVisible();
    await expect(page.getByTestId("adapter-status-list")).toBeVisible();
    await expect(page.getByTestId("live-event-stream")).toBeVisible();
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    const layout = await page.evaluate(() => ({
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
    }));
    expect(layout.scrollWidth).toBeLessThanOrEqual(layout.clientWidth);
    expect(consoleIssues).toEqual([]);
  });

  test("shows static display mode when the local runtime API is unavailable", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await page.route("http://127.0.0.1:8765/**", (route) => route.abort("connectionrefused"));
    await page.goto("./");
    await expect(page.getByTestId("run-console-section")).toBeVisible();
    await expect(page.getByTestId("runtime-api-status")).toBeVisible();
    await expect(page.getByTestId("runtime-api-help")).toContainText("python.exe -X utf8 network_demo\\runtime_api\\serve.py");
    await expect(page.getByTestId("runtime-timeline")).toBeVisible();
    await expect(page.getByTestId("app-ready")).toBeVisible();
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("starts a run in running state, polls staged events, updates artifacts, and can load results", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await mockRuntimeHealth(page);
    await mockPackageUpload(page);
    const getRunPayload = await mockSuccessfulRun(page);

    await page.goto("./");
    await expect(page.getByTestId("runtime-api-status")).toBeVisible();
    await uploadMockPackage(page);
    await expect(page.getByTestId("package-validation-result")).toContainText("production_applicable=false");
    await expect(page.getByTestId("runtimeScenarioScope")).toHaveValue("all");
    await expect(page.getByTestId("runtime-dry-run-toggle")).not.toBeChecked();
    await expect(page.getByTestId("run-benchmark-toggle")).toBeChecked();
    await expect(page.getByTestId("run-gate-toggle")).toBeChecked();
    await expect(page.getByTestId("run-final-check-toggle")).toBeChecked();

    await page.getByTestId("start-run-button").click();
    await expect(page.getByTestId("run-status")).toContainText("running");
    await expect(page.getByTestId("current-stage-card")).toContainText("running");
    await expect(page.getByTestId("runtime-stage-package_validation")).toHaveAttribute("data-stage-status", "completed");
    await expect(page.getByTestId("runtime-stage-diagnosis")).toHaveAttribute("data-stage-status", "completed");
    await expect(page.getByTestId("adapter-status-list")).toContainText("run_competition_demo");
    await expect(page.getByTestId("artifact-list")).toContainText("adapter_run_competition_demo.stdout.log");

    expect(getRunPayload()).toMatchObject({
      dry_run: false,
      scenario_scope: "all",
      run_benchmark: true,
      run_gate: true,
      run_final_check: true,
    });
    await expect(page.getByTestId("run-status")).toContainText("completed");
    await expect(page.getByTestId("runtime-stage-final_award_check")).toHaveAttribute("data-stage-status", "completed");
    await expect(page.getByTestId("progress-percent")).toContainText("100%");
    await expect(page.getByTestId("adapter-status-list")).toContainText("run_final_award_check");
    await expect(page.getByTestId("live-event-stream")).toContainText("artifact_packaging");
    await expect(page.getByTestId("runtime-progress")).toContainText("completed");
    await expect(page.getByTestId("artifact-list")).toContainText("run_summary.json");
    await expect(page.getByTestId("artifact-list")).toContainText("benchmark_report.json");
    await expect(page.getByTestId("artifact-list")).toContainText("production_readiness_gate.json");
    await expect(page.getByTestId("artifact-list")).toContainText("final_award_check.json");

    await page.getByTestId("load-run-results-button").click();
    await expect(page.getByTestId("loaded-run-banner")).toContainText("run-mock-001");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("defaults to defense demo mode, loads full demo package, and keeps expected warnings green", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await mockRuntimeHealth(page);
    await mockDemoFullPackage(page);
    const getRunPayload = await mockWarningDemoRun(page);

    await page.goto("./");
    await expect(page.getByTestId("runtime-mode-select")).toHaveValue("defense_demo");
    await page.getByTestId("load-demo-package-button").click();
    await expect(page.getByTestId("package-validation-result")).toContainText("10");
    await expect(page.getByTestId("package-validation-result")).toContainText("production_applicable=false");
    await expect(page.getByTestId("runtimeScenarioScope")).toHaveValue("all");
    await expect(page.getByTestId("runtime-warning-panel")).toContainText("production_applicable=false");

    await page.getByTestId("start-run-button").click();

    expect(getRunPayload()).toMatchObject({
      dry_run: false,
      scenario_scope: "all",
      run_benchmark: true,
      run_gate: true,
      run_final_check: true,
    });
    await expect(page.getByTestId("run-status")).toContainText("completed");
    await expect(page.getByTestId("runtime-stage-production_gate")).toHaveAttribute("data-stage-status", "completed");
    await expect(page.getByTestId("runtime-stage-final_award_check")).toHaveAttribute("data-stage-status", "completed");
    await expect(page.getByTestId("runtime-stage-production_gate")).toContainText("warning");
    await expect(page.getByTestId("runtime-warning-panel")).toContainText("run_production_readiness_gate");
    await expect(page.getByTestId("runtime-warning-panel")).toContainText("real_operator_profile");
    await expect(page.getByTestId("runtime-progress")).toContainText("completed with boundary warnings");
    await expect(page.getByTestId("runtime-progress")).not.toContainText("failures");

    await page.getByTestId("load-run-results-button").click();
    await expect(page.getByTestId("loaded-run-banner")).toContainText("acceptance_state=warning");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("demo_ready=true");
    expect(consoleIssues).toEqual([]);
  });

  test("highlights failed stages while preserving later artifacts and load results", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await mockRuntimeHealth(page);
    await mockPackageUpload(page, { packageId: "pkg-failed-chain-001", scenarioId: "CASE-5G-SPEED-DROP-001" });
    const getRunPayload = await mockFailedRun(page);

    await page.goto("./");
    await uploadMockPackage(page);
    await page.getByTestId("start-run-button").click();

    expect(getRunPayload()).toMatchObject({
      dry_run: false,
      scenario_scope: "all",
      run_benchmark: true,
      run_gate: true,
      run_final_check: true,
    });
    await expect(page.getByTestId("run-status")).toContainText("failed");
    await expect(page.getByTestId("runtime-stage-benchmark")).toHaveAttribute("data-stage-status", "failed");
    await expect(page.getByTestId("current-stage-card")).toContainText("failed");
    await expect(page.getByTestId("live-event-stream")).toContainText("run_benchmark.py failed");
    await expect(page.getByTestId("runtime-progress")).toContainText("full chain finished with failures");
    await expect(page.getByTestId("runtime-progress")).not.toContainText("full diagnosis complete");
    await expect(page.getByTestId("artifact-list")).toContainText("adapter_run_benchmark.stderr.log");
    await expect(page.getByTestId("artifact-list")).toContainText("adapter_run_production_readiness_gate.stdout.log");
    await expect(page.getByTestId("artifact-list")).toContainText("adapter_run_final_award_check.stdout.log");
    await expect(page.getByTestId("artifact-list")).toContainText("production_readiness_gate.json");
    await expect(page.getByTestId("artifact-list")).toContainText("final_award_check.json");

    await page.getByTestId("load-run-results-button").click();
    await expect(page.getByTestId("loaded-run-banner")).toContainText("status=failed");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("competition_ready=false");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("controlled_pilot_ready=false");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("full review mode keeps true adapter failures red", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await mockRuntimeHealth(page);
    await mockPackageUpload(page, { packageId: "pkg-failed-chain-001", scenarioId: "CASE-5G-SPEED-DROP-001" });
    await mockFailedRun(page);

    await page.goto("./");
    await page.getByTestId("runtime-mode-select").selectOption("full_review");
    await uploadMockPackage(page);
    await page.getByTestId("start-run-button").click();

    await expect(page.getByTestId("runtime-stage-benchmark")).toHaveAttribute("data-stage-status", "failed");
    await expect(page.getByTestId("current-stage-card")).toContainText("failed");
    await expect(page.getByTestId("runtime-progress")).toContainText("full chain finished with failures");
    expect(consoleIssues).toEqual([]);
  });

  test("can request an explicit dry-run summary without running Python adapters", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    let receivedRunPayload = null;
    await mockRuntimeHealth(page);
    await mockPackageUpload(page, {
      packageId: "pkg-dry-run-001",
      scenarioCount: 1,
      scenarioId: "CASE-DRY-RUN-001",
      packageName: "dry-run-runtime-package.zip",
    });
    await page.route("http://127.0.0.1:8765/runs", async (route) => {
      receivedRunPayload = route.request().postDataJSON();
      await route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-dry-001",
          package_id: "pkg-dry-run-001",
          status: "running",
          production_applicable: false,
          config: receivedRunPayload,
        }),
      });
    });
    await page.route("http://127.0.0.1:8765/runs/run-dry-001", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({ run_id: "run-dry-001", status: "completed", production_applicable: false, config: receivedRunPayload }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs/run-dry-001/events", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-dry-001",
          events: [
            stageEvent(1, "package_validation", "completed", "Input package validated."),
            stageEvent(2, "diagnosis", "completed", "Diagnosis execution was simulated."),
            stageEvent(3, "artifact_packaging", "completed", "Dry-run artifacts are packaged."),
            stageEvent(4, "completed", "completed", "Dry-run completed successfully."),
          ],
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs/run-dry-001/artifacts", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-dry-001",
          artifacts: [{ artifact_id: "artifact-dry-summary", run_id: "run-dry-001", name: "run_summary.json", content_type: "application/json", size_bytes: 512 }],
        }),
      }),
    );

    await page.goto("./");
    await uploadMockPackage(page, "dry-run-runtime-package.zip");
    await page.getByTestId("runtime-dry-run-toggle").check();
    await page.getByTestId("start-run-button").click();

    expect(receivedRunPayload).toMatchObject({
      dry_run: true,
      run_benchmark: true,
      run_gate: true,
      run_final_check: true,
    });
    await expect(page.getByTestId("run-status")).toContainText("completed");
    await expect(page.getByTestId("runtime-progress")).toContainText("dry-run summary");
    await expect(page.getByTestId("artifact-list")).toContainText("run_summary.json");
    expect(consoleIssues).toEqual([]);
  });

  test("surfaces package validation failures from the mock runtime API", async ({ page }) => {
    const consoleIssues = collectConsoleIssues(page);
    await mockRuntimeHealth(page);
    await page.route("http://127.0.0.1:8765/packages/upload", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          package: { package_id: "pkg-bad-001", name: "bad.zip", valid: false, scenario_count: 0, scenarios: [] },
          validation: {
            valid: false,
            scenario_count: 0,
            errors: ["missing required file: data/alarm_events.json"],
            warnings: [],
            manifest: { production_applicable: false },
            production_applicable: false,
            scenarios: [],
          },
        }),
      }),
    );

    await page.goto("./");
    await uploadMockPackage(page, "bad.zip");
    await expect(page.getByTestId("package-validation-result")).toContainText("data/alarm_events.json");
    await expect(page.getByTestId("start-run-button")).toBeDisabled();
    expect(consoleIssues).toEqual([]);
  });
});
