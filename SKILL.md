---
name: human-friendly-output
description: >-
  Use when authoring or distilling human-facing documents, technical reports,
  specs, or AI responses; auditing readability; or aggregating 3+ related
  documents into a single-page HTML review digest.
  当需要撰写或改写给人看的文档/方案/报告、精简长文文字墙、检查文档可读性，或把多份关联文档聚合成单页 HTML 审阅看板时使用。
---

# Human-Friendly Output

## 核心结论与原则（3 条铁律）

人脑工作记忆一次只能处理约 **4 个信息块**，且默认**扫描而非逐字阅读**。所有输出遵守三条底线：

1. **人机分轨**：人类视图（Human View）只呈现意图、差异、风险与待拍板项；完备明细（Agent Context）下沉到折叠区或底层文档。
2. **零信息丢失**：只重构信息层级、载体与表达方式，**绝不删减**业务规则、接口契约、边界条件或证据锚点。
3. **以身作则**：对话回复默认控制在 **1 屏内**，结论置顶，结尾给出 2～3 个按需下钻选项。

## 4 种工作模式（按需加载）

| 模式 | 触发场景 | 加载参考与动作 |
|---|---|---|
| **Author**（撰写） | 新写方案、汇报、说明、总结 | 读 [presentation-rules.md](references/presentation-rules.md) 与 [expression-rules.md](references/expression-rules.md)，套用 [decision-header.md.tpl](templates/decision-header.md.tpl) |
| **Distill**（提炼改写） | 长文档或文字墙难读，需提炼为人话视图 | 同上；原文档保留为事实底座，新视图置顶结论并链接原证据 |
| **Audit**（可读性审查） | 检查文档或模板的可读性缺陷 | 先运行 `scripts/lint_readability.py`，再按规范给出 Before / After 改法 |
| **Digest**（多文档看板） | 关联文档 ≥ 3 份，来回切文件成本高 | 读 [html-digest-guide.md](references/html-digest-guide.md)，基于 [review-digest.html.tpl](templates/review-digest.html.tpl) 生成单页只读 HTML |

## 日常对话接入边界

Skill 默认按需加载，不会自动拦截每次短问答。若要约束日常对话的冗长偏置，将 [always-on-rule-snippet.md](templates/always-on-rule-snippet.md) 复制到目标项目的 `AGENTS.md`、`CLAUDE.md` 或系统提示词中。

## 交付前自检

1. **机械检查**：运行 `python3 -B scripts/lint_readability.py <输出文件> --strict`。
2. **3 问人工抽查**：
   - 读者能否在 **30 秒内**看懂“改了啥 / 风险在哪 / 要拍什么板”？
   - 抽象规则是否配了 **1 个具体例子**？
   - 原始约束、边界与证据是否 **零丢失**？
