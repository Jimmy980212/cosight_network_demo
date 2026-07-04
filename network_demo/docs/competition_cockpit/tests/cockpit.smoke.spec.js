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

test.describe("NetSight competition cockpit", () => {
  test("loads, switches all scenarios, supports Judge Mode, and matches source JSON", async ({ page, request }) => {
    const consoleIssues = [];
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));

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
    await expect(page.getByTestId("score-quadrants")).toContainText("创新性");
    await expect(page.getByTestId("score-quadrants")).toContainText("技术深度");
    await expect(page.getByTestId("score-quadrants")).toContainText("完整度与实用性");
    await expect(page.getByTestId("score-quadrants")).toContainText("商业与社会价值");
    await expect(page.getByTestId("dag-flow")).toBeVisible();
    await expect(page.getByTestId("decision-frontier-section")).toBeVisible();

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

    const expectedProbes = secondScenario.eig_active_probes || [];
    await expect(page.getByTestId("eig-probe-card")).toHaveCount(expectedProbes.length);
    if (expectedProbes.length) {
      await expect(page.getByTestId("eig-probe-card").first()).toContainText(String(expectedProbes[0].mcp_tool));
      await expect(page.getByTestId("eig-probe-card").first()).toContainText(String(expectedProbes[0].information_gain));
    }

    await page.getByTestId("judge-mode-toggle").click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-judge-mode", "true");
    await expect(page.getByTestId("judge-summary-card")).toContainText("为什么能拿高分");

    await page.getByTestId("demo-mode-button").click();
    await expect(page.locator(".phase-pill.active")).toContainText("痛点");
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-demo-phase", "pain");

    await page.locator('[data-phase-button="tcegr"]').click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-demo-phase", "tcegr");
    await expect(page.getByTestId("algorithm-section")).toHaveClass(/is-highlighted/);

    await page.locator('[data-phase-button="boundary"]').click();
    await expect(page.getByTestId("blocker-section")).toHaveClass(/is-highlighted/);
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");

    expect(consoleIssues).toEqual([]);
  });

  test("renders mobile without hiding core controls", async ({ page }) => {
    const consoleIssues = [];
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("./");
    await expect(page.getByTestId("scenario-select")).toBeVisible();
    await expect(page.getByTestId("demo-mode-button")).toBeVisible();
    await expect(page.getByTestId("judge-mode-toggle")).toBeVisible();
    await expect(page.getByTestId("run-console-section")).toBeVisible();
    await expect(page.getByTestId("package-file-input")).toBeVisible();
    await expect(page.getByTestId("start-run-button")).toBeVisible();
    await expect(page.getByTestId("demo-rail")).toBeVisible();
    await expect(page.getByTestId("overview-section")).toBeVisible();
    await expect(page.getByTestId("score-quadrants")).toBeVisible();
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    const layout = await page.evaluate(() => ({
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
    }));
    expect(layout.scrollWidth).toBeLessThanOrEqual(layout.clientWidth);
    expect(consoleIssues).toEqual([]);
  });

  test("shows static display mode when the local runtime API is unavailable", async ({ page }) => {
    const consoleIssues = [];
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));
    await page.route("http://127.0.0.1:8765/**", (route) => route.abort("connectionrefused"));

    await page.goto("./");

    await expect(page.getByTestId("run-console-section")).toBeVisible();
    await expect(page.getByTestId("runtime-api-status")).toContainText("静态展示模式");
    await expect(page.getByTestId("runtime-api-help")).toContainText("python.exe -X utf8 network_demo\\runtime_api\\serve.py");
    await expect(page.getByTestId("app-ready")).toBeVisible();
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("uploads a package, starts a mock run, shows logs/artifacts, and keeps judge cockpit working", async ({ page }) => {
    const consoleIssues = [];
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));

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
    await page.route("http://127.0.0.1:8765/packages/upload", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          package: {
            package_id: "pkg-mock-001",
            name: "mock-runtime-package.zip",
            valid: true,
            scenario_count: 1,
            scenarios: [{ scenario_id: "CASE-MOCK-001", name: "Mock package scenario" }],
          },
          validation: {
            valid: true,
            scenario_count: 1,
            errors: [],
            warnings: [],
            manifest: { production_applicable: false, data_boundary: "synthetic_or_sanitized_replay" },
            scenarios: [{ scenario_id: "CASE-MOCK-001", name: "Mock package scenario" }],
          },
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-mock-001",
          package_id: "pkg-mock-001",
          status: "completed",
          production_applicable: false,
          config: { run_benchmark: true, run_gate: true, run_final_check: true },
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs/run-mock-001/events", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-mock-001",
          events: [
            { sequence: 1, event: "package_validated", message: "Input package validated." },
            { sequence: 2, event: "dry_run_completed", message: "Dry-run artifacts are available." },
          ],
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs/run-mock-001/artifacts", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-mock-001",
          artifacts: [
            {
              artifact_id: "artifact-summary",
              run_id: "run-mock-001",
              name: "run_summary.json",
              content_type: "application/json",
              size_bytes: 512,
            },
            {
              artifact_id: "artifact-md",
              run_id: "run-mock-001",
              name: "run_summary.md",
              content_type: "text/markdown",
              size_bytes: 256,
            },
          ],
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/artifacts/artifact-summary", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          artifact_id: "artifact-summary",
          run_id: "run-mock-001",
          name: "run_summary.json",
          summary: {
            status: "completed",
            scenario_count: 1,
            production_applicable: false,
            competition_ready: true,
            controlled_pilot_ready: true,
          },
        }),
      }),
    );

    await page.goto("./");
    await expect(page.getByTestId("runtime-api-status")).toContainText("API 已连接");

    await page.getByTestId("package-file-input").setInputFiles({
      name: "mock-runtime-package.zip",
      mimeType: "application/zip",
      buffer: Buffer.from("mock zip bytes"),
    });

    await expect(page.getByTestId("package-validation-result")).toContainText("校验通过");
    await expect(page.getByTestId("package-scenario-list")).toContainText("CASE-MOCK-001");
    await expect(page.getByTestId("start-run-button")).toBeEnabled();

    await page.getByTestId("run-benchmark-toggle").check();
    await page.getByTestId("run-gate-toggle").check();
    await page.getByTestId("run-final-check-toggle").check();
    await page.getByTestId("start-run-button").click();

    await expect(page.getByTestId("run-status")).toContainText("completed");
    await expect(page.getByTestId("runtime-log-panel")).toContainText("package_validated");
    await expect(page.getByTestId("runtime-log-panel")).toContainText("dry_run_completed");
    await expect(page.getByTestId("artifact-list")).toContainText("run_summary.json");

    await page.getByTestId("load-run-results-button").click();
    await expect(page.getByTestId("loaded-run-banner")).toContainText("run-mock-001");
    await expect(page.getByTestId("loaded-run-banner")).toContainText("production_applicable=false");

    await page.getByTestId("scenario-select").selectOption("CASE-RADIO-INTERFERENCE-002");
    await expect(page.getByTestId("active-scenario-title")).toContainText("CASE-RADIO-INTERFERENCE-002");
    await page.getByTestId("judge-mode-toggle").click();
    await expect(page.getByTestId("app-ready")).toHaveAttribute("data-judge-mode", "true");
    await expect(page.getByTestId("algorithm-section")).toContainText("T-CEGR");
    await expect(page.getByTestId("blocker-section")).toContainText("production_applicable=false");
    expect(consoleIssues).toEqual([]);
  });

  test("can request Python adapter execution when the runtime API is explicitly promoting docs", async ({ page }) => {
    const consoleIssues = [];
    let receivedRunPayload = null;
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));

    await page.route("http://127.0.0.1:8765/health", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          status: "ok",
          runtime_root: "D:/tmp/Co-Sight-Co-Sight-Claw/network_demo/runtime_runs",
          promote_to_docs: true,
          production_applicable: false,
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/packages/upload", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          package: {
            package_id: "pkg-promote-001",
            name: "promote-runtime-package.zip",
            valid: true,
            scenario_count: 1,
            scenarios: [{ scenario_id: "CASE-PROMOTE-001", name: "Promote package scenario" }],
          },
          validation: {
            valid: true,
            scenario_count: 1,
            errors: [],
            warnings: [],
            manifest: { production_applicable: false, data_boundary: "synthetic_or_sanitized_replay" },
            scenarios: [{ scenario_id: "CASE-PROMOTE-001", name: "Promote package scenario" }],
          },
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs", async (route) => {
      receivedRunPayload = route.request().postDataJSON();
      await route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-promote-001",
          package_id: "pkg-promote-001",
          status: "completed",
          production_applicable: false,
          config: receivedRunPayload,
        }),
      });
    });
    await page.route("http://127.0.0.1:8765/runs/run-promote-001/events", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-promote-001",
          events: [
            { sequence: 1, event: "package_validated", message: "Input package validated." },
            { sequence: 2, event: "python_adapter_completed", message: "Existing Python adapter completed." },
          ],
        }),
      }),
    );
    await page.route("http://127.0.0.1:8765/runs/run-promote-001/artifacts", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "run-promote-001",
          artifacts: [
            {
              artifact_id: "artifact-adapter",
              run_id: "run-promote-001",
              name: "adapter_run_final_award_check.json",
              content_type: "application/json",
              size_bytes: 512,
            },
          ],
        }),
      }),
    );

    await page.goto("./");
    await page.getByTestId("package-file-input").setInputFiles({
      name: "promote-runtime-package.zip",
      mimeType: "application/zip",
      buffer: Buffer.from("mock zip bytes"),
    });
    await page.getByTestId("runtime-execute-adapters-toggle").check();
    await page.getByTestId("run-benchmark-toggle").check();
    await page.getByTestId("run-gate-toggle").check();
    await page.getByTestId("run-final-check-toggle").check();
    await page.getByTestId("start-run-button").click();

    expect(receivedRunPayload).toMatchObject({
      dry_run: false,
      run_benchmark: true,
      run_gate: true,
      run_final_check: true,
    });
    await expect(page.getByTestId("runtime-log-panel")).toContainText("python_adapter_completed");
    await expect(page.getByTestId("artifact-list")).toContainText("adapter_run_final_award_check.json");
    expect(consoleIssues).toEqual([]);
  });

  test("surfaces package validation failures from the mock runtime API", async ({ page }) => {
    const consoleIssues = [];
    page.on("console", (message) => {
      if (["error", "warning"].includes(message.type())) consoleIssues.push(`${message.type()}: ${message.text()}`);
    });
    page.on("pageerror", (error) => consoleIssues.push(`pageerror: ${error.message}`));

    await page.route("http://127.0.0.1:8765/health", (route) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify({ status: "ok", production_applicable: false, promote_to_docs: false }),
      }),
    );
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
            scenarios: [],
          },
        }),
      }),
    );

    await page.goto("./");
    await page.getByTestId("package-file-input").setInputFiles({
      name: "bad.zip",
      mimeType: "application/zip",
      buffer: Buffer.from("bad zip bytes"),
    });

    await expect(page.getByTestId("package-validation-result")).toContainText("校验失败");
    await expect(page.getByTestId("package-validation-result")).toContainText("data/alarm_events.json");
    await expect(page.getByTestId("start-run-button")).toBeDisabled();
    expect(consoleIssues).toEqual([]);
  });
});
