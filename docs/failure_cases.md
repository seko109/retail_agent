# 故障复现与判断依据

| 注入条件 | 预期行为 | 验证位置 |
|---|---|---|
| A 匹配，B 连续超时 | 只重试 B，返回 lookup_failed | tests/test_order_lookup.py |
| 方案版本正确但补差超限 | 传递 over_budget，禁止误报成功 | tests/test_replan.py |
| 商品缺货或报价变化 | replan_required，修改工具调用为零 | tests/test_idempotency.py |
| 响应丢失后重发确认 | 回放已有回执 | tests/test_idempotency.py |
| 同一版本并发提交 | 比对回执、商品和支付流水 | evaluation/run.py |
| 取消后删除退款记录 | 余额变化但流水缺失，提示复核 | python -m examples.cancel |
| 拆分退款或退错账户 | 按原支付 ID、账户和累计金额检查 | python -m examples.refunds |

取消实验手动制造不一致，仅在内存中运行。compare_replan 保留旧练习对比入口，当前两个版本均已修正。
