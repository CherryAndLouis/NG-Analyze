import {
  ActivityHeatmap,
  AreaChart,
  Button,
  Callout,
  Card,
  CardBody,
  CardHeader,
  ChartComparisonGrid,
  ChartContainer,
  CollapsibleSection,
  Dialog,
  Divider,
  Fluency,
  Grid,
  H1,
  H2,
  ImprovementDisclosure,
  ImprovementList,
  MetricsGrid,
  ReportSection,
  ReportShell,
  Row,
  SendToChatButton,
  SourceLocationsDisclosure,
  Stack,
  Table,
  Tag,
  Text,
  canvasSemanticSpacing,
} from "qoder/canvas";
import { useState } from "react";
import canvasData from "./canvas.json";

const report = canvasData;

const taskLoopReaderCopyStyle = { maxWidth: 940 };

const DIMENSION_SUMMARY_EXAMPLE = "Example: project guidance makes the main workflow clear, but ownership for cross-cutting changes is not documented.";

function list(value) {
  return Array.isArray(value) ? value : [];
}

function clampScore(value) {
  const score = Number(value);
  if (!Number.isFinite(score)) return 0;
  return Math.max(0, Math.min(100, score));
}

function projectName() {
  return report.summary?.projectName ?? "Better Harness Report";
}

function textValue(value) {
  return typeof value === "string" ? value.trim() : "";
}

function openingStrengths() {
  const explicit = list(report.summary?.strengths).map(textValue).filter(Boolean);
  return explicit.length ? explicit.slice(0, 3) : ["Reviewed project signals are organized into dimensions and issue findings."];
}

function averageScore(dimensions) {
  if (dimensions.length === 0) return 0;
  return Math.round(dimensions.reduce((sum, row) => sum + clampScore(row.score), 0) / dimensions.length);
}

function scoreTone(score) {
  if (score >= 70) return "success";
  if (score >= 40) return "warning";
  return "danger";
}

function stageStatus(score) {
  if (score >= 70) return "high";
  if (score >= 40) return "medium";
  if (score > 0) return "low";
  return "blocked";
}

function fluencyReason(row) {
  return textValue(row?.summary) || "这个维度暂时没有经过复核的评分说明。";
}

function dimensionFluencyStages(dimensions) {
  return dimensions.map((row) => {
    const score = clampScore(row.score);
    const usesGenericBand = row.id !== "learning-capture";
    return {
      id: row.id,
      name: taskLoopDimensionLabel(row.id),
      score,
      ...(usesGenericBand ? { status: stageStatus(score), blocker: score <= 20 } : {}),
    };
  });
}

function taskLoopDimensionLabel(id) {
  if (!id) return "未观察到";
  return dimensionLabel(id, list(report.summary?.dimensions));
}

function dimensionLabel(ref, dimensions) {
  const match = dimensions.find((row) => row?.id === ref);
  return match?.label ?? ref;
}

function dimensionFluencyTooltip(row) {
  return {
    content: fluencyReason(row),
  };
}

function severityTone(value) {
  const normalized = textValue(value).toLowerCase();
  if (normalized === "critical") return "danger";
  if (normalized === "high") return "warning";
  if (normalized === "medium") return "info";
  return "neutral";
}

function severityRank(value) {
  const order = { Critical: 0, High: 1, Medium: 2, Low: 3 };
  return order[textValue(value)] ?? 4;
}

function practiceRows() {
  return list(report.summary?.aiAgentPractice?.coverageRows);
}

function inspectedSurfaces() {
  return list(report.summary?.aiAgentPractice?.inspectedSurfaces);
}

function usesChineseReaderCopy() {
  const locale = textValue(report.summary?.locale);
  if (locale) return locale.toLowerCase().startsWith("zh");
  return true;
}

function taskLoopCopy(english, chinese) {
  return usesChineseReaderCopy() ? chinese : english;
}

function TaskLoopReportHeader({ findings }) {
  const sources = practiceRows().filter((row) => Number(row?.count) > 0);
  const overview = textValue(report.summary?.overview);
  return (
    <Stack gap={8}>
      <H1>{projectName()}</H1>
      {overview ? <Text tone="secondary" style={{ ...taskLoopReaderCopyStyle, lineHeight: 1.5 }}>{overview}</Text> : null}
      <Row gap={10} align="center" wrap>
        <Text size="sm" tone="secondary">
          {taskLoopCopy(`${findings.length} prioritized improvements`, `${findings.length} 项优先优化`)}
        </Text>
        {sources.length ? (
          <Text size="sm" tone="secondary">
            {taskLoopCopy(`${sources.length} practice source types`, `${sources.length} 类实践来源`)}
          </Text>
        ) : null}
      </Row>
    </Stack>
  );
}

function TaskLoopFluency({ dimensions }) {
  if (dimensions.length === 0) return null;
  return (
    <Stack style={{ maxHeight: 200, overflow: "hidden" }}>
      <Fluency
        projectName={projectName()}
        stages={dimensionFluencyStages(dimensions)}
        tooltip={(_stage, index) => dimensionFluencyTooltip(dimensions[index])}
        height={180}
        highThreshold={70}
        mediumThreshold={40}
        showStageLabels
      />
    </Stack>
  );
}

function practiceCount(row) {
  const value = Number(row?.count);
  return Number.isInteger(value) ? value : "—";
}

function practiceDescription(surface) {
  const descriptions = {
    Rules: taskLoopCopy("Project rules and constraints", "项目规则和约束"),
    Skills: taskLoopCopy("Reusable task procedures", "可复用的任务流程"),
    Memory: taskLoopCopy("Project knowledge and experience", "项目知识和经验"),
    MCP: taskLoopCopy("External tool connectors", "外部工具连接器"),
    Hooks: taskLoopCopy("Lifecycle event handlers", "生命周期事件处理"),
    Plugins: taskLoopCopy("Installed extensions", "已安装的扩展"),
    "Git Repository": taskLoopCopy("Version control system", "版本控制系统"),
    "CI/CD": taskLoopCopy("Continuous integration pipeline", "持续集成流水线"),
    "Test Configuration": taskLoopCopy("Test infrastructure setup", "测试基础设施配置"),
    Documentation: taskLoopCopy("Project documentation", "项目文档"),
  };
  return descriptions[surface] ?? surface;
}

function practiceScopeCell(row) {
  const scopes = list(row?.scopes).map(textValue).filter(Boolean);
  if (!scopes.length) return <Text size="sm" tone="tertiary">—</Text>;
  return <Text size="sm" tone="tertiary">{scopes.join(" · ")}</Text>;
}

function visiblePracticePaths(paths) {
  return list(paths).slice(0, 5);
}

function practiceSourceCell(row) {
  const [firstPath] = visiblePracticePaths(row?.paths);
  return firstPath
    ? <Text size="sm" tone="secondary" style={{ overflowWrap: "anywhere" }}>{firstPath}</Text>
    : <Text size="sm" tone="tertiary">{taskLoopCopy("No source location recorded", "未记录来源位置")}</Text>;
}

function taskLoopPracticeColumns() {
  return [
    {
      key: "surface",
      title: taskLoopCopy("Asset", "资产"),
      role: "label",
      render: (row) => (
        <Stack gap={3}>
          <Text size="sm" weight="semibold">{row.surface ?? taskLoopCopy("Surface", "能力面")}</Text>
          <Text size="sm" tone="secondary">{practiceDescription(row.surface)}</Text>
        </Stack>
      ),
    },
    {
      key: "coverage",
      title: taskLoopCopy("Coverage", "覆盖范围"),
      role: "metric",
      render: (row) => (
        <Stack gap={4}>
          <Text size="sm" weight="semibold">
            {taskLoopCopy(`${practiceCount(row)} sources`, `${practiceCount(row)} 个来源`)}
          </Text>
          {practiceScopeCell(row)}
        </Stack>
      ),
    },
    {
      key: "source",
      title: taskLoopCopy("Representative source", "代表来源"),
      role: "description",
      render: practiceSourceCell,
    },
  ];
}

function TaskLoopPracticeTable({ rows = practiceRows() }) {
  if (rows.length === 0) {
    return <Text tone="secondary">{taskLoopCopy("No Agent assets recorded.", "未记录 Agent 工程资产。")}</Text>;
  }
  return (
    <Table
      columns={taskLoopPracticeColumns()}
      rows={rows}
      rowKey={(row) => row.surface ?? "surface"}
      density="default"
      resizable={false}
      emptyText={taskLoopCopy("No Agent asset coverage recorded", "未记录 Agent 工程资产覆盖")}
    />
  );
}

function severityLabel(value) {
  const labels = {
    Critical: ["Critical", "紧急"],
    High: ["High", "高"],
    Medium: ["Medium", "中"],
    Low: ["Low", "低"],
  }[value];
  return labels ? taskLoopCopy(labels[0], labels[1]) : value ?? "—";
}

function TaskLoopFindingItem({ row }) {
  const expectedOutput = list(row.expectedOutput).filter((item) => textValue(item));
  const [dimensionRef] = list(row.dimensionRefs);
  return (
    <ImprovementDisclosure
      severity={severityLabel(row.severity)}
      severityTone={severityTone(row.severity)}
      stage={dimensionRef ? taskLoopDimensionLabel(dimensionRef) : undefined}
      title={row.title ?? row.id}
      description={textValue(row.reason) || undefined}
      cause={textValue(row.reason) || taskLoopCopy("No cause was recorded.", "未记录原因。")}
      expectedOutputs={expectedOutput}
      action={(
        <SendToChatButton
          variant="tertiary"
          text={row.aiFixPrompt}
          options={{ submit: false }}
          disabled={!row.aiFixPrompt}
          style={{ fontSize: 11, lineHeight: "14px" }}
        >
          {taskLoopCopy("Plan AI Fix", "规划 AI 修复")}
        </SendToChatButton>
      )}
      labels={{
        details: taskLoopCopy("View details", "查看详情"),
        cause: taskLoopCopy("Cause", "原因"),
        expectedOutput: taskLoopCopy("Expected Output", "预期结果"),
        note: taskLoopCopy(
          "Plan AI Fix opens the full fix instructions in chat for review before sending.",
          "规划 AI 修复会先在对话中打开完整修复指令，供发送前检查。",
        ),
      }}
    />
  );
}

function TaskLoopFindingList({ findings }) {
  return (
    <>
      {findings.map((row) => <TaskLoopFindingItem key={row.id} row={row} />)}
    </>
  );
}

function TaskLoopReport() {
  const dimensions = list(report.summary?.dimensions);
  const findings = list(report.findings).sort((left, right) => severityRank(left.severity) - severityRank(right.severity));
  const highFindings = findings.filter((row) => row.severity === "Critical" || row.severity === "High");
  const mediumFindings = findings.filter((row) => row.severity === "Medium");
  
  return (
    <ReportShell ariaLabel={taskLoopCopy("Better Harness report", "Better Harness 报告")} density="comfortable">
      <Stack gap={canvasSemanticSpacing.reportSection}>
        <TaskLoopReportHeader findings={findings} />

        <ReportSection
          title={taskLoopCopy("Agent Work Loop", "Agent 工作流")}
          meta={`${dimensions.length} ${taskLoopCopy("dimensions", "个维度")}`}
          compact
        >
          <TaskLoopFluency dimensions={dimensions} />
        </ReportSection>

        <ImprovementList
          id="prioritized-improvements"
          title={taskLoopCopy("Prioritized improvements", "优先优化项")}
          summary={taskLoopCopy(
            `${findings.length} total · ${highFindings.length} high · ${mediumFindings.length} medium`,
            `共 ${findings.length} 项 · ${highFindings.length} 个高优先级 · ${mediumFindings.length} 个中优先级`,
          )}
        >
          <TaskLoopFindingList findings={findings} />
        </ImprovementList>

        <ReportSection
          title={taskLoopCopy("AI Agent Practices", "AI Agent 实践")}
          meta={`${practiceRows().length} ${taskLoopCopy("surfaces", "个能力面")}`}
        >
          <TaskLoopPracticeTable />
        </ReportSection>

        <ReportSection title={taskLoopCopy("Priority Moves", "优先行动")}>
          <Stack gap={12}>
            <Text size="sm" tone="secondary" style={taskLoopReaderCopyStyle}>
              {taskLoopCopy(
                "Recommended sequence to address the most impactful issues first.",
                "建议按以下顺序解决最有影响的问题。"
              )}
            </Text>
            {list(report.priorityMoves).map((move, index) => (
              <Card key={move.findingId} size="sm">
                <CardBody style={{ padding: 12 }}>
                  <Stack gap={8}>
                    <Row gap={8} align="center" wrap>
                      <Tag tone={index === 0 ? "danger" : index === 1 ? "warning" : "info"}>{`#${move.rank}`}</Tag>
                      <Text weight="semibold">{move.action}</Text>
                    </Row>
                    <Text size="sm" tone="secondary">{move.rationale}</Text>
                  </Stack>
                </CardBody>
              </Card>
            ))}
          </Stack>
        </ReportSection>
      </Stack>
    </ReportShell>
  );
}

export default TaskLoopReport;