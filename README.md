# Lark Hire 漏斗分析 Skill

飞书招聘（Lark Hire）**只读、可审计**的招聘漏斗分析工作流：对单个 `job_id` 做周期动作、同队列转化、期末库存与流程异常分析，并在用户确认后发布为受限的飞书文档看板。

> 本项目是 opencode / Claude 等 AI Agent 的 Skill 实现，内置 Python 分析、渲染与校验脚本，以及完整的指标口径与执行规范。

## 特性

- **只读口径**：默认不淘汰、不推进、不改写招聘系统任何数据
- **严格转化**：只有“明确通过 / 明确不通过”进入通过率分母；待评价、部分评价、冲突、爽约、取消、进行中与未来安排全部排除
- **周期 vs 队列分离**：周期动作量不是同一候选人队列，不与队列动作相除冒充转化率
- **双口径覆盖**：面试阶段原始库存与“有明确面试通过证据”的已验证覆盖同时展示，互相替代视为违规
- **身份化数据采集**：`access-probes.json` → `resolve_data_access.py` 路由，bot 身份实调端点并校验字段覆盖；API 覆盖不了的字段才走已登录飞书招聘页面只读补齐，按资源（jobs / applications / interviews / talents / evaluations / offers / people）独立降级
- **可解释的洞见**：每条洞见按“现象—数据与分母—假设—验证方式—行动”输出，相关性不写成因果
- **质量门**：`validate_output.py` 校验口径勾稽、SVG 可解析、无未替换占位符，不通过不得对外声称完成
- **发布验收**：用户确认后才发布飞书文档，发布后回读验证并生成 `publish-evidence.json`

## 目录结构

```
lark-hire-funnel-analysis/
├── SKILL.md                        # Skill 主入口与执行顺序
├── agents/openai.yaml              # 子代理配置（Codex 筛选）
├── assets/
│   ├── default-config.json         # 分析默认配置
│   └── report-template.xml         # 报告模板（含占位符）
├── references/                     # 口径规范（数据加载时不重复读取）
│   ├── request-routing.md          # 请求解析：岗位、周期、候选与输出范围
│   ├── lark-hire-data-access.md    # 飞书 Hire API 端点、身份与权限探测
│   ├── normalization.md            # 轮次、状态、去重等归一化规则
│   ├── metrics-insights.md         # 指标公式与洞见解释
│   ├── exception-rules.md          # SLA、责任人与异常审计规则
│   ├── period-weekly.md            # 1–10 天周期加载
│   ├── period-biweekly.md          # 11–22 天周期加载
│   ├── period-monthly.md           # 23–45 天与 46 天以上分块加载
│   └── lark-doc-dashboard.md       # 飞书文档/画板发布与回读验收
└── scripts/
    ├── resolve_data_access.py      # 资源级数据访问路由（生成 access-plan.json）
    ├── analyze_hire.py             # 清洗、去重、轮次拆分与指标计算
    ├── render_dashboard.py         # 渲染漏斗图 / 周期图与报告草稿
    ├── validate_output.py          # 质量门校验（报告 + SVG + 发布证据）
    └── tests/                      # pytest 单元测试
```

## 快速开始

```powershell
# 1. 先建立访问探针，做身份化路由（见 references/lark-hire-data-access.md）
python scripts/resolve_data_access.py --input access-probes.json --output access-plan.json

# 2. 采集数据并组装 raw-hire-data.json（由 Agent 按 SKILL.md 执行）

# 3. 分析指定周期（周/双周/月度按长度自动路由）
python scripts/analyze_hire.py --input raw-hire-data.json --start YYYY-MM-DD --end YYYY-MM-DD --config assets/default-config.json --output-dir output
# 指定创建人归因时追加：--creator-id <id>

# 4. 渲染报告与图表
python scripts/render_dashboard.py --analysis output/analysis.json --template assets/report-template.xml --output-dir output

# 5. 质量门校验
python scripts/validate_output.py --analysis output/analysis.json --report output/report.xml --svg output/funnel.svg --svg output/period.svg

# 6. 测试
python -m pytest scripts/tests
```

## 不可突破的数据口径

| 口径 | 要求 |
|---|---|
| 面试阶段 ≠ 通过面试 | 处于“面试”阶段只算库存，不算任何面试结果 |
| 通过率分母 | 仅限明确通过 / 明确不通过；未闭环状态一律排除 |
| 周期动作量 | 不是同一候选人队列，不得相邻相除称为转化率 |
| 库存与覆盖 | 原始库存与已验证覆盖同时展示，不得互相替代 |
| 缺失数据 | 只能降级为部分报告，不得补猜结果 |
| 发布验收 | 未通过 `validate_output.py`，不得声称“看板已完成”“可以分享” |

## 质量门（validate_output.py）

- `明确结果 ≤ 已结束面试 ≤ 已安排面试`
- 每轮 `通过 + 不通过 = 明确结果`，各轮状态与安排数勾稽
- 通过率分母不含未闭环状态
- 原始覆盖、已验证覆盖与缺失字段分别展示
- 报告无未替换占位符；两张 SVG（漏斗图 / 周期图）非空且可解析

## 常见失败与处理

| 失败 | 处理 |
|---|---|
| 把“scope 已开通”当成 bot 可用 | 授权列表只作线索，用 bot 实调目标端点并校验返回字段 |
| 一个端点失败就整批改走浏览器 | 按资源独立路由，仅缺失字段降级 |
| 多面试官意见不一致仍算明确结果 | 标记 `partial_feedback` / `conflict`，排除出通过率 |
| 把 `round=1` 固定当一面 | 先看轮次名称与流程顺序，再判断 0 基或 1 基 |
| 无权限时继续推断 | 先身份化端点探针，再浏览器只读补齐；仍缺失才输出部分报告 |

## 依赖

- Python 3.10+（仅标准库与 pytest）
- 飞书应用凭据与 `lark-cli`（采集数据用，见 `references/lark-hire-data-access.md`）
- 飞书 Hire 相关 scope：按 `references/lark-hire-data-access.md` 的资源级清单申请

## License

未包含开源协议文件；如需开源请自行添加 LICENSE 并更新本说明。
