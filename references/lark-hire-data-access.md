# 飞书招聘数据访问

## 先区分三种证据

1. **授权清单证据**：`GET /open-apis/application/v6/scopes` 的 `grant_status=1` 只说明租户存在该 scope 授权。返回结构不提供 user/bot 身份维度，不能单独证明 bot 可用。
2. **端点可用证据**：使用计划中的身份调用实际 Hire 端点，工具执行成功、业务请求成功且目标字段返回。
3. **页面可见证据**：已登录同一租户的飞书招聘页面能打开目标职位，并能看到本次所需字段。

按 2 > 3 > 1 判断可用性。不得因为授权清单显示“已开通”就跳过端点探针，也不得因为 bot 探针失败就否认 user 身份的授权事实。

## 身份与错误解释

- Hire 批量数据默认使用 bot 身份。
- 飞书文档、画板、文档回读和保持打开使用 user 身份。
- `99991672 app_scope_not_applied`：当前应用身份没有该端点所需授权。即使同名 scope 在 user 身份已开通，这个错误仍成立。
- `1002003 user access token not support`：该路由不支持 user token；不要继续用 user 身份重试，也不要据此要求用户重登。
- `ok == true` 只代表外层工具执行成功。仍要检查业务错误、分页状态和目标字段。
- 端点返回成功但关联对象或字段为空时，先区分“真实为空”和“scope 导致静默省略”；使用已知样本或页面可见字段做一次结构验证。

只有在“实际端点以所需身份失败、浏览器不能补齐、该字段又是报告必需”三项同时成立时，才要求新增权限。权限申请必须写明 scope、身份、失败端点和受影响指标。

用户说明权限已开通时，优先重新执行端点和字段探针；不要把同一份 scope 清单再次发给用户。

## 资源级探针

为每类资源记录独立探针，不把一个接口的结果外推到全部 Hire API：

```json
{
  "grant_listing": {
    "identity_distinguishable": false,
    "scopes": [{"scope": "hire:talent:readonly", "granted": true}]
  },
  "resources": {
    "applications": {
      "required": true,
      "requested_fields": ["application_id", "talent_id", "creator_id", "stage_history"],
      "api": {
        "identity": "bot",
        "ok": true,
        "verified_fields": ["application_id", "talent_id", "stage_history"]
      },
      "browser": {
        "available": true,
        "verified_fields": ["creator_id"]
      }
    }
  }
}
```

运行 `scripts/resolve_data_access.py` 生成 `access-plan.json`。授权清单不参与“可用”判定，只用于解释和生成精确权限建议。

## 基线接口

调用前用 `lark-openapi-explorer` 确认当前版本、参数和分页字段：

- `GET /open-apis/hire/v1/jobs`
- `GET /open-apis/hire/v1/jobs/:job_id/recruiter`
- `GET /open-apis/hire/v1/job_processes`
- `GET /open-apis/hire/v1/applications`
- `GET /open-apis/hire/v1/applications/:application_id/get_detail`
- `GET /open-apis/hire/v1/interviews`
- `GET /open-apis/hire/v1/interview_round_types`

按需补充：

- `GET /open-apis/hire/v1/talents/:talent_id`
- `GET /open-apis/hire/v1/evaluations`
- `GET /open-apis/hire/v1/offers`
- 联系人批量读取接口，用于 ID 到显示名映射

职位列表通常已包含 HC、部门、状态和流程 ID；招聘团队可由 recruiter 接口补齐。除非报告确实需要复合职位详情或招聘需求状态，不申请 `hire:job.composite_info:readonly` 或招聘需求类 scope。

职位列表可用 `assistant_id_list` 辅助筛选招聘协助人，但最终范围仍以选定的 `job_id` 为准。

## 浏览器只读补齐

1. 先检查已登录浏览器中的飞书招聘标签页；若默认浏览器没有会话，再检查用户常用 Chrome。
2. 优先接管已有的同租户招聘标签页；页面被其他任务占用时，新开标签访问从现有 URL 已确认的租户 `/hire`，不要猜租户域名。
3. 验证登录成功、目标职位名/`job_id` 一致，并确认所需字段可见。
4. 允许补齐人才、评价、Offer、创建人、轮次名称或 API 静默省略的关联字段。
5. 不读取 Cookie、本地存储或 token；不点击推进、淘汰、评价、安排面试、编辑职位、导出等写入或扩散数据的操作。
6. 只采集报告必需字段，记录页面路径、采集时刻和字段覆盖；不要把候选人正文或联系方式写进来源元数据。
7. 结束后关闭临时测试页，保留用户原有页面。

页面能看到“面试”库存只证明当前阶段可见；只有候选人详情、面试安排或评价中的明确轮次与结论才可进入轮次转化。

## 分页与限速

1. 所有列表读取到 `has_more == false`。
2. 保存每页 `page_token`、记录数和请求时间到来源说明，不保存凭证。
3. 投递列表可能只有 application ID；必须逐条读取详情或按字段浏览器补齐。
4. 逐条详情读取控制在每秒不超过 10 次；遇到限流按响应提示退避。
5. 单页失败时重试，并把永久失败页列入 `quality.missing_fields` 或来源警告。
6. 不把分页局部结果冒充全量。

## 采集字段

### job

至少包含职位 ID、名称、部门、负责人、状态、HC。

### processes

至少包含流程 ID、阶段 ID、阶段名、阶段类型、阶段顺序和面试轮次类型。

### applications

至少包含 application ID、job ID、talent ID、候选人名、创建人 ID、有效状态、创建/修改时间、当前阶段、阶段历史和 Offer。

### interviews

至少包含 interview ID、application ID、安排创建时间（`biz_create_time` / `create_time`）、开始/结束时间、轮次数字、轮次类型名称、总体结论、评价提交时间、面试官评价列表、取消和爽约状态。历史截点分析缺少安排创建时间时，未来场次的“截点时是否已安排”必须标为未知。

### people 与 snapshot

`people` 用用户 ID 映射显示名；`snapshot` 记录采集时刻和租户时区。

## 来源标记

每类资源写入：

- `status`：`api`、`browser_readonly`、`hybrid`、`partial` 或 `unavailable`
- `identity`：`bot`、`user`、`user_session` 或实际组合
- `verified_by`：`endpoint_probe`、`field_coverage` 或 `visible_page`
- `covered_fields`、`missing_fields`、失败端点和业务错误码

禁止记录 access token、Cookie、候选人联系方式或其他不需要的敏感字段。部分报告把未知值留空并解释，不从当前阶段推断面试结果。

## 官方核对入口

- [查询租户授权状态](https://open.feishu.cn/document/application-v6/scope/list.md)
- [应用权限体系概述](https://open.feishu.cn/document/server-docs/application-scope/introduction.md)
- [获取投递详情](https://open.feishu.cn/document/hire-v1/candidate-management/delivery-process-management/application/get_detail)
- [获取人才详情](https://open.feishu.cn/document/server-docs/hire-v1/candidate-management/talent/get)
- [获取简历评估列表](https://open.feishu.cn/document/server-docs/hire-v1/candidate-management/delivery-process-management/evaluation/list)
- [获取 Offer 列表](https://open.feishu.cn/document/server-docs/hire-v1/candidate-management/delivery-process-management/offer/list)
