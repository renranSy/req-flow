import fs from "node:fs";
import path from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { StringEnum } from "@earendil-works/pi-ai";
import { Type } from "typebox";

const ActionTypeSchema = StringEnum(
  ["click", "input", "select", "highlight", "wait", "scroll"],
  {
    description: "步骤动作类型：click 点击、input 输入、select 下拉选择、highlight 高亮规则讲解、wait 等待、scroll 滚动",
  },
);

const LocatorSchema = Type.Object(
  {
    css: Type.String({
      description: '最稳定的 CSS 选择器，优先使用 [data-testid="..."] 或 #id；wait 步骤可留空字符串',
    }),
    testId: Type.Optional(Type.String({ description: "目标元素的 data-testid 属性值（若有）" })),
    text: Type.Optional(Type.String({ description: "目标元素的可见文本（若有）" })),
    tag: Type.Optional(Type.String({ description: "目标 HTML 标签名，如 button / input / select / div" })),
    ariaLabel: Type.Optional(Type.String({ description: "目标元素的 aria-label（若有）" })),
    placeholder: Type.Optional(Type.String({ description: "输入框的 placeholder（若有）" })),
    name: Type.Optional(Type.String({ description: "表单元素的 name 属性（若有）" })),
  },
  { additionalProperties: false },
);

const FlowStepSchema = Type.Object(
  {
    type: ActionTypeSchema,
    title: Type.String({ minLength: 1, maxLength: 120, description: "简短明确的步骤标题（用于演示提词）" }),
    narration: Type.String({ maxLength: 600, description: "给研发/测试讲解的业务规则说明、阈值或注意事项" }),
    locator: LocatorSchema,
    value: Type.Optional(
      Type.String({ description: "当 type 为 input 或 select 时填入真实贴合业务的示例值，其余可留空" }),
    ),
    delayMs: Type.Optional(
      Type.Integer({ minimum: 250, maximum: 6000, description: "执行该步骤后的停顿毫秒数，默认 950" }),
    ),
  },
  { additionalProperties: false },
);

const SubmitFlowParamsSchema = Type.Object(
  {
    name: Type.String({ minLength: 1, maxLength: 120, description: "业务流程名称" }),
    description: Type.String({ maxLength: 400, description: "业务流程目标与评审重点说明" }),
    steps: Type.Array(FlowStepSchema, {
      minItems: 1,
      maxItems: 50,
      description: "按执行顺序排列的交互操作步骤数组",
    }),
  },
  { additionalProperties: false },
);

interface DomCatalogEntry {
  css?: string;
  testId?: string;
  text?: string;
  tag?: string;
  options?: string[];
}

function loadWorkspaceContext(cwd: string): { html: string; catalog: DomCatalogEntry[] } {
  let html = "";
  let catalog: DomCatalogEntry[] = [];
  try {
    html = fs.readFileSync(path.join(cwd, "prototype.html"), "utf-8");
  } catch {
    // ignore missing file
  }
  try {
    const raw = fs.readFileSync(path.join(cwd, "dom_catalog.json"), "utf-8");
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) catalog = parsed;
  } catch {
    // ignore missing file
  }
  return { html, catalog };
}

export default function (pi: ExtensionAPI) {
  // Guard workspace against accidental file mutations during flow planning
  pi.on("tool_call", async (event) => {
    const blocked = new Set(["write", "edit", "bash", "powershell"]);
    if (blocked.has(event.toolName)) {
      return {
        block: true,
        reason: `规划阶段工作区为只读，不允许调用 ${event.toolName}。请读取参考文件后调用 submit_flow_script 提交流程。`,
      };
    }
  });

  pi.registerTool({
    name: "submit_flow_script",
    label: "Submit Flow Script",
    description:
      "提交经过强 Schema 约束的结构化业务演示流程操作集合。工具会自动校验每个步骤的选择器是否真实存在于当前 HTML 原型中；若校验失败会返回具体错误供你修正后重新提交。",
    parameters: SubmitFlowParamsSchema,
    async execute(_toolCallId, params, _signal, _onUpdate, ctx) {
      const { html, catalog } = loadWorkspaceContext(ctx.cwd);
      const knownTestIds = new Set(
        catalog.map((e) => (e.testId || "").trim()).filter(Boolean),
      );
      const issues: string[] = [];

      const normalizedSteps = params.steps.map((step, index) => {
        const stepNo = index + 1;
        const loc = step.locator;
        const testId = (loc.testId || "").trim();
        const css = (loc.css || "").trim();
        const text = (loc.text || "").trim();
        const tag = (loc.tag || "").trim();
        const ariaLabel = (loc.ariaLabel || "").trim();
        const placeholder = (loc.placeholder || "").trim();
        const nameAttr = (loc.name || "").trim();
        const val = (step.value || "").trim();

        if (step.type !== "wait") {
          if (!css && !testId && !text && !ariaLabel && !placeholder && !nameAttr) {
            issues.push(`第 ${stepNo} 步（${step.title}）缺少定位信息，请至少提供有效的 css 或 testId。`);
          }

          if (testId && html) {
            const existsInCatalog = knownTestIds.has(testId);
            const existsInHtml =
              html.includes(`data-testid="${testId}"`) ||
              html.includes(`data-testid='${testId}'`) ||
              html.includes(testId);
            if (!existsInCatalog && !existsInHtml) {
              issues.push(
                `第 ${stepNo} 步（${step.title}）的 testId="${testId}" 未在 prototype.html 或 dom_catalog.json 中找到，请核对真实元素属性。`,
              );
            }
          }

          const idMatch = css.match(/^#([A-Za-z0-9_-]+)$/);
          if (idMatch && html) {
            const idVal = idMatch[1];
            if (!html.includes(`id="${idVal}"`) && !html.includes(`id='${idVal}'`)) {
              issues.push(
                `第 ${stepNo} 步（${step.title}）的 CSS 选择器 "#${idVal}" 未在 prototype.html 中找到对应 id，请核对源码。`,
              );
            }
          }
        }

        if ((step.type === "input" || step.type === "select") && !val) {
          issues.push(`第 ${stepNo} 步（${step.title}）类型为 ${step.type}，必须提供具体的示例值 value。`);
        }

        return {
          id: `step_pi_${stepNo}_${Math.random().toString(36).slice(2, 7)}`,
          type: step.type,
          title: step.title.trim(),
          narration: step.narration.trim(),
          locator: {
            css: css || (testId ? `[data-testid="${testId}"]` : ""),
            testId,
            text,
            tag,
            ariaLabel,
            placeholder,
            name: nameAttr,
          },
          value: step.value ?? "",
          delayMs: typeof step.delayMs === "number" ? step.delayMs : 950,
        };
      });

      if (issues.length > 0) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text:
                "流程校验未通过，请根据以下问题核对 prototype.html 与 dom_catalog.json 后重新调用 submit_flow_script：\n" +
                issues.map((item) => `- ${item}`).join("\n"),
            },
          ],
          details: {
            validated: false,
            issues,
          },
        };
      }

      const flow = {
        name: params.name.trim(),
        description: params.description.trim(),
        source: "ai" as const,
        steps: normalizedSteps,
      };

      return {
        content: [
          {
            type: "text",
            text: `流程「${flow.name}」已校验通过（共 ${flow.steps.length} 步）。现在请用 2-4 句面向产品经理的自然中文概述流程要点，不要提及 Schema、选择器或工具名称，也无需在正文重复输出 JSON。`,
          },
        ],
        details: {
          validated: true,
          schemaEnforced: true,
          flow,
        },
      };
    },
  });
}
