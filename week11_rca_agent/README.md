# Week 11：可解释 RCA Agent

## 项目定位

本周把第 6–10 周积累的 Metrics、Logs、Traces/Topology、Deployment 和历史故障案例组合成一条可审计的根因分析流水线。系统不会只凭某一个异常指标就宣判根因，而是先形成统一证据包，再用透明规则给多个候选服务打分，最后输出包含证据引用、置信度和人工处置建议的 RCA 报告。

这套实现适合 Agentic AIOps 实习展示，因为它覆盖了三个关键能力：跨数据源取证、依赖传播推理、结构化诊断报告。当前默认使用本地 JSON，保证任何面试官克隆仓库后都能复现；将来只需替换查询适配器，就可以接入 Prometheus、Loki/Elasticsearch、Jaeger 和 CI/CD API。

## 核心数据流

```text
alert.json
   -> validate_alert()                    校验输入契约
   -> collect_evidence()                  收集指标/日志/发布/拓扑/历史案例
   -> analyze_propagation()               判断告警服务是根因还是受害者
   -> apply_rules()                       生成并排序根因候选
   -> build_report()                      引用证据并生成处置建议
   -> reports/*_rca_report.json           保存可审计结果
```

## 目录职责

```text
week11_rca_agent/
  rca_core/
    schema.py       # Alert/RCA Report 字段校验与时间解析
    topology.py     # 下游遍历、黄金指标信号、传播分析
    evidence.py     # 多源证据查询与统一 evidence item
    rules.py        # 确定性规则、候选打分、解释文本
    reporting.py    # 报告结构、证据引用、建议动作
    pipeline.py     # 单告警和全场景编排
  data/             # 可重复的故障证据数据
  tests/            # 30+ 个行为测试（契约、规则、拓扑、LLM 防御解析与 CLI）
  day71...day77/    # 每日独立学习入口
  reports/          # 运行后生成的 RCA 报告
```

## 快速开始

以下命令均在项目根目录 `C:\path\to\aiops-practice` 的 PowerShell 中运行。

运行第 11 周全部测试：

```powershell
cd .\week11_rca_agent
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider
```

运行全部三个故障场景：

```powershell
..\.venv\Scripts\python.exe -B -m rca_core.pipeline
```

只分析一个告警：

```powershell
..\.venv\Scripts\python.exe -B -m rca_core.pipeline --alert-id ALERT-071-002
```

可选的真实 LLM 只用于证据约束下的二次总结，确定性报告始终保留。以 DeepSeek 的 OpenAI-compatible API 为例：

```powershell
$env:LLM_API_KEY = "你的密钥"
$env:LLM_BASE_URL = "https://api.deepseek.com"
$env:LLM_MODEL = "deepseek-chat"
..\.venv\Scripts\python.exe -B .\day75_rca_report\demo_report.py --mode llm --save
```

不要把密钥写入 JSON、源码或 README。API 不可用、返回非法 JSON 或引用未知证据 ID 时，`RCAWorkflow` 会保留确定性报告并把 `generation.status` 标记为 `fallback`。

正常情况下，终端会显示每个告警的 `root` 和 `confidence`，完整证据写入 `reports/`。三个场景应该得到不同的优先根因，这证明系统不是把同一套模板套给所有告警。

## 每日学习路径

| 天数 | 产物 | 重点 |
|---|---|---|
| Day 71 | `schema.py` + contract demo | 区分症状、相关性与根因，定义 I/O 契约 |
| Day 72 | `rules.py` + rule demo | 规则、证据权重、候选排序与置信度 |
| Day 73 | `topology.py` + propagation demo | 沿下游依赖识别级联故障和受害者服务 |
| Day 74 | `evidence.py` + evidence demo | 统一指标、日志、发布、拓扑和历史案例 |
| Day 75 | `reporting.py` + report demo | 让每个诊断结论都能回指真实证据 |
| Day 76 | `pipeline.py` + three scenarios | 端到端运行三个不同故障场景 |
| Day 77 | tests + review demo | 周复盘、演示话术和项目边界 |

## 实习面试表达

可以把本周项目概括为：我实现了一套 evidence-first 的 RCA Agent。它先根据告警时间和服务拓扑查询指标、错误日志、最近发布与历史案例，再通过可解释规则对候选根因排序。对于 `service_a` 延迟告警，系统能够识别 `service_a` 可能只是等待下游的受害者，并把异常下游提高到根因候选首位。最终报告保留证据 ID、置信度和人工确认动作，避免 LLM 或规则凭空下结论。

## 工程边界

- 置信度是规则分数，不是统计概率，不能解释为“99% 一定正确”。
- 时间相关只会提高怀疑程度；发布发生在告警之前不等于发布必然导致故障。
- 本地 JSON 负责可重复演示，生产环境需要真实查询适配器、鉴权、超时、重试和审计。
- 系统只给出建议，不自动回滚或重启服务，保留 Human-in-the-loop。

## 验收清单

- [ ] `pytest` 显示全部测试通过。
- [ ] 七个每日模块的 `--help` 都能正常运行。
- [ ] 三个告警生成三份结构化报告。
- [ ] 每个根因候选至少引用一条真实 evidence item。
- [ ] 能解释“告警服务”和“根因服务”为什么可能不同。
