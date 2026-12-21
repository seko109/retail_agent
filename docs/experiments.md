# 如何复现实验

| 命令 | 验证内容 |
|---|---|
| python -m unittest discover -v | 定位、联合规划、方案版本、对话、退款和确认保护 |
| python -m evaluation.policy | 对照日期筛选前后的条款编号 |
| python -m evaluation.run | MySQL、FastAPI TestClient、并发确认、固定模型回放 |
| python -m evaluation.run --online | 在上一项基础上追加 DeepSeek 政策问答 |

[重构后实测](../evaluation/results/offline.json) 使用 MySQL 8.4.8。预算 7999 分被拒，调整到 8000 分后删除键盘，旧版确认被拒。两线程提交版本 3，回执一致，最终耳机变为 black，键盘不变，仅产生一笔 30 元模拟流水。该实验未测吞吐或真实支付。

[日期样本](../evaluation/datasets/policy_dates.json) 使用人工构造的新旧政策和同一个查询。日期过滤使正确匹配从 1/3 变为 3/3，不能外推到整个知识库。

[原实验记录](../evaluation/results/retail_lab_results.json) 中 DeepSeek 两轮调用、一次 policy。该记录仅验证政策问答。[旧版报告](historical-report.md) 保留原脚本名称与历史测试数量，新仓库请按 README 运行。
