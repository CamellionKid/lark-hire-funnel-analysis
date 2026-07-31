# 飞书文档看板发布

## 目录

- [发布前](#发布前)
- [文档结构](#文档结构)
- [画板写入](#画板写入)
- [图片降级](#图片降级)
- [回读验收](#回读验收)
- [发布证据](#发布证据)

## 发布前

1. 已在对话中交付分析摘要。
2. 已明确询问是否创建飞书文档，并收到当次确认。
3. `validate_output.py` 的离线质量门通过。
4. 文档使用 user 身份创建在租户内，访问范围受限。
5. 候选人姓名按用户已确认要求直接显示，不创建公开分享链接。

## 文档结构

使用 `assets/report-template.xml`。固定包含：

- 摘要 KPI 与口径提醒
- 周期动作漏斗
- 一面/周期趋势图
- 一面、二面等轮次明细表
- 期末库存
- 异常清单
- 创建人卡点表
- 结构化洞见
- 数据质量和一致性说明

最多两张图：

1. 周期动作漏斗。
2. 周度用一面状态，双周用前后段对比，月度或长周期用趋势。

## 画板写入

1. 用 `lark-doc` 创建文档并写入报告 XML。
2. 找到两个 whiteboard 占位块的 board ID。
3. 用 `lark-whiteboard` 分别写入图形。
4. 每次写入后执行 `whiteboard +query --output_as image`。
5. 保存返回图片并实际查看，确认非空、文字和图形可见。

不能依赖文档 DOM 中的 “Empty Board” 文本判断画板是否成功；画板是独立内容，必须 query 回读。

## 图片降级

画板更新、query 或目视检查失败时：

1. 使用已生成的 `funnel.svg` 和 `period.svg`；若文档接口不接受 SVG，再转换为 PNG。
2. 通过文档媒体上传/插入流程放入同一位置。
3. 回读文档，确认图片块存在且资源可访问。

画板和图片两种方式都失败时，保留文本表格并明确“可视化未完成”。不得声称看板完成或可分享。

## 回读验收

通过 `lark-doc` 回读并检查：

- 标题与岗位、周期一致。
- 周期动作表明确写“非同一候选人队列”。
- 一面、二面等轮次已拆分。
- 通过率分母说明存在。
- 原始覆盖与已验证覆盖同时出现。
- 异常清单和创建人卡点表非占位文本。
- 数据质量与缺失字段存在。
- 两个画板 query 图片已目视通过，或两张降级图片已回读通过。

最后在浏览器中打开文档并保持打开。

## 发布证据

写入 `publish-evidence.json`：

```json
{
  "document_id": "doccn...",
  "job_id": "job-1",
  "period_start": "2026-07-23",
  "period_end": "2026-07-30",
  "report_sha256": "与本次report.xml一致的SHA-256",
  "document_fetch_ok": true,
  "document_opened": true,
  "document_checks": {
    "title_ok": true,
    "scope_ok": true,
    "tables_non_placeholder": true,
    "coverage_labels_ok": true,
    "rounds_ok": true,
    "exceptions_ok": true,
    "data_quality_ok": true
  },
  "boards": [
    {
      "name": "周期动作漏斗",
      "update_ok": true,
      "query_ok": true,
      "image_bytes": 12345,
      "visual_checked": true
    },
    {
      "name": "面试轮次或周期趋势",
      "update_ok": true,
      "query_ok": true,
      "image_bytes": 12345,
      "visual_checked": true
    }
  ]
}
```

`job_id`、周期和 `report_sha256` 必须绑定本次 analysis/report，禁止复用旧文档的验收记录。若使用图片降级，在证据中仍记录两个可视化项，并补充 `fallback: "image"`、`upload_ok`、`document_fetch_visible`、图片字节数和目视结果；运行校验前确保它们代表实际可见内容。
