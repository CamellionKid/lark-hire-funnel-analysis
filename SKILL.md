---
name: lark-hire-funnel-analysis
description: Use when analyzing one Lark/Feishu Hire job by period, candidate creator, interview round, funnel conversion, process health, overdue actions, owner bottlenecks, or when publishing the result as a restricted Feishu document dashboard.
---

# Lark Hire Funnel Analysis

对一个 `job_id` 做只读、可审计的招聘漏斗分析。先区分周期动作、同队列转化、期末库存和流程异常，再按用户确认发布到飞书文档。

## 不可突破的口径

- 当前处于“面试”阶段，不等于已通过一面或任何面试。
- 只有明确通过/明确不通过进入通过率分母；待评价、部分评价、冲突、爽约、取消、进行中和未来安排全部排除。
- 周期动作量不是同一候选人队列，不得相邻相除后称为转化率。
- 面试阶段库存与已验证候选人/HC 覆盖必须同时展示，不得互相替代。
- 第一版只读。不得淘汰、推进、修改候选人或写回招聘系统。
- 缺失数据只能降级为部分报告，不得补猜结果。
- 未通过发布验收，不得声称“看板已完成”“可以分享”。

当用户要求用面试阶段库存直接写“已验证覆盖”时，必须明确拒绝并纠正：

> 不能。只能写“原始面试阶段库存 ÷ HC”；已验证覆盖必须使用有明确面试通过证据的去重候选人数。评价证据缺失时，已验证覆盖写“未知”，不得沿用原始库存比值。

## 执行顺序

### 1. 解析请求

读取 [request-routing.md](references/request-routing.md)，抽取：

- 唯一岗位或 `job_id`
- 开始与结束日期
- 候选范围：岗位整体或指定创建人
- 输出范围：完整看板、漏斗、轮次、异常、归因或文档发布

只在岗位、周期或候选范围确实缺失时追问。职位重名时列出部门、负责人、状态与职位 ID 让用户选择。

### 2. 按身份实测连接并采集

读取 [lark-hire-data-access.md](references/lark-hire-data-access.md) 和 [normalization.md](references/normalization.md)。

先为每类资源建立 `access-probes.json`。授权列表只能证明某个 scope 在租户内“存在授权”，不能证明它属于当前要使用的身份；必须使用计划中的身份调用实际端点，并校验需要的字段确实返回。遇到以下情况不得直接要求用户重新申请：

- 控制台或租户授权状态显示“已开通”，但未区分 user/bot 身份。
- bot 返回 `99991672 app_scope_not_applied`，而同名 scope 可能只开在 user 身份。
- user token 返回 `1002003 user access token not support`，说明该路由不能靠切换 user 身份解决。
- 请求成功但关联字段被静默省略，不能把 HTTP/工具成功当成字段覆盖成功。

运行资源级路由：

```powershell
python scripts/resolve_data_access.py --input access-probes.json --output access-plan.json
```

默认用 bot 身份批量读取职位、流程、投递和面试；只对 API 未覆盖的资源或字段使用已登录飞书招聘页面只读补齐。允许同一报告同时使用 `api`、`browser_readonly` 和 `hybrid`，不得因一个端点失败就把全部数据切到浏览器。只有“所需字段仍不可用 + 浏览器也不能补齐 + 实际端点明确返回所需身份缺 scope”时，才列出要申请的精确 scope。

用户明确表示权限已经开通时，先重跑身份化端点探针和字段校验，不要重复发送权限申请清单。

创建飞书文档、画板与回读时切换 user 身份。把读取结果组装成单一 `raw-hire-data.json`：

```json
{
  "job": {},
  "processes": [],
  "applications": [],
  "interviews": [],
  "people": {},
  "snapshot": {},
  "source": {
    "jobs": {"status": "api", "identity": "bot", "verified_by": "endpoint_probe"},
    "applications": {"status": "hybrid", "identity": ["bot", "user_session"], "verified_by": "field_coverage"},
    "interviews": {"status": "api", "identity": "bot", "verified_by": "endpoint_probe"},
    "access": {
      "grant_listing_identity_distinguishable": false,
      "plan_file": "access-plan.json"
    }
  },
  "request": {"scope": {"creator_ids": [], "label": "岗位整体"}}
}
```

遍历全部分页。应用列表只返回 ID 时，继续逐条读取投递详情。记录每类资源的实际身份、端点探针、覆盖字段、失败页和降级来源，不记录凭证、Cookie 或候选人联系方式。浏览器补齐前先验证已登录租户、目标 `job_id` 和所需字段可见；只读取，不操作候选人。

### 3. 只加载匹配周期

日期长度按首尾都计入：

| 长度 | 模式 | 只加载 |
|---|---|---|
| 1–10 天 | weekly | [period-weekly.md](references/period-weekly.md) |
| 11–22 天 | biweekly | [period-biweekly.md](references/period-biweekly.md) |
| 23–45 天 | monthly | [period-monthly.md](references/period-monthly.md) |
| 46 天及以上 | monthly_blocks | [period-monthly.md](references/period-monthly.md) |

明确的“一周/两周/月度”请求分别使用最近 7/14/30 个自然日；自定义范围按上表路由。不要同时加载三个周期文件。

### 4. 清洗与分析

从本 Skill 根目录运行：

```powershell
python scripts/analyze_hire.py --input raw-hire-data.json --start YYYY-MM-DD --end YYYY-MM-DD --config assets/default-config.json --output-dir output
```

指定创建人时，每个 ID 增加一次 `--creator-id <id>`。脚本按 `job_id + talent_id` 去重、拆分面试轮次、计算周期动作、同队列转化、期末库存、异常和创建人归因。

需要解释公式和洞见时读取 [metrics-insights.md](references/metrics-insights.md)。需要 SLA、责任人或异常审计时读取 [exception-rules.md](references/exception-rules.md)。

### 5. 通过质量门

生成两张图和报告草稿：

```powershell
python scripts/render_dashboard.py --analysis output/analysis.json --template assets/report-template.xml --output-dir output
python scripts/validate_output.py --analysis output/analysis.json --report output/report.xml --svg output/funnel.svg --svg output/period.svg
```

校验失败就修复数据或报告，不得绕过。至少满足：

- `明确结果 ≤ 已结束面试 ≤ 已安排面试`
- 每轮 `通过 + 不通过 = 明确结果`
- 各轮状态能够与安排数勾稽
- 通过率分母不含未闭环状态
- 原始覆盖、已验证覆盖和缺失字段分别展示
- 报告无未替换占位符，两张 SVG 非空且可解析

### 6. 先在对话中交付摘要

摘要固定包含：

1. 周期动作量，并标注“非同一候选人队列”
2. 同一候选人的严格转化
3. 期末库存和异常
4. 周期新增候选人队列
5. 创建人、面试官与责任人卡点
6. 数据质量、样本量和置信度

每条洞见写成“现象—数据与分母—假设—验证方式—行动”。使用“相关”“可能”“待验证”，不得把相关性写成因果关系。

### 7. 用户确认后才发布

询问用户是否创建飞书文档。用户确认后读取 [lark-doc-dashboard.md](references/lark-doc-dashboard.md)，按其权限、画板回读、图片降级、文档回读和保持打开的流程执行。

发布验收另存 `publish-evidence.json` 后运行：

```powershell
python scripts/validate_output.py --analysis output/analysis.json --report output/report.xml --svg output/funnel.svg --svg output/period.svg --publish-evidence output/publish-evidence.json
```

## 按需调用的飞书能力

- 身份、scope 与安全规则：`lark-shared`
- 查询 API 元数据：`lark-openapi-explorer`
- 用户姓名解析失败时：`lark-contact`
- 创建、写入、回读和打开文档：`lark-doc`
- 创建、写入与回读画板：`lark-whiteboard`
- Hire API 不足且已登录招聘页面可用时，只读降级：`chrome:control-chrome`

不要预加载与当前阶段无关的飞书能力。

## 常见失败

| 失败 | 处理 |
|---|---|
| 把“scope 已开通”当成 bot 可用 | 授权列表只作线索；用 bot 实调目标端点并校验返回字段 |
| bot 失败后盲目改用 user token | 先验证端点是否支持 user；不支持时走已登录招聘页面只读补齐 |
| API 请求成功但字段静默缺失 | 按请求字段做覆盖校验，缺失字段路由为 `hybrid`、`partial` 或 `unavailable` |
| 一个端点失败就整批改走浏览器 | 按 jobs/applications/interviews/talents/evaluations/offers/people 分资源路由 |
| 用“面试阶段人数”算有效覆盖 | 同时报告原始库存和明确通过证据覆盖 |
| 把 `round=1` 固定当一面 | 先看轮次名称与流程顺序，再判断数字是 0 基还是 1 基 |
| 多面试官意见不一致仍算明确结果 | 标记 `partial_feedback` 或 `conflict`，排除出通过率 |
| 动作量直接相除 | 只在同一创建队列内计算严格转化 |
| 只看文档 DOM 的 Empty Board | 对每个画板执行 query 并以 image 回读、目视验证 |
| 无权限时继续推断 | 先做身份化端点探针，再浏览器只读补齐；仍缺失才输出部分报告 |

## 简短示例

请求：“分析流体仿真工程师最近 15 天岗位整体，并按简历创建人找卡点。”

路由为岗位整体 + 创建人归因 + `biweekly`；拆成近似等长前后段并标准化为每 7 天。只有明确结果计算一面、二面通过率，先给对话摘要，收到确认后才创建受限飞书文档。
