# ADR：个人贡献放在接收端交换合同

2026-12-01，丁宏业 231880397。

## 背景

E13 的 A→B 交接有两端：A 侧 `handoff_a_to_b.make_handoff` 生成 fixed-md 信封，B 侧 `consume_on_b.consume` 读取交换包、复核清单与身份，再调用 B 自己的 DRAFT/MDFixer 实现。主责的 10 项测试覆盖生产者与 `service.py` 边界，李玄同的 9 项覆盖生产者 URI 逃逸、摘要格式与 Compose 结构；接收端函数 `consume_on_b.py` 此前没有任何测试，而 B12 的回包与反向签收恰好建立在这个函数上。

## 决策

在 `labs/e13e14/tests/` 新增 `test_exchange_231880397.py`，只测接收端可离线验证的约束：清单逐文件重算、A 报告身份相等、目标提交一致、拒绝时留 receipt 但不留可消费报告、输出目录不复用、receipt 产物可复核。不修改 `consume_on_b.py`、compose 或服务实现。

## 备选方案

- 在 `consume_on_b.py` 增加 `schema_version`/`provider`/`image_id` 校验：真实交换包字段正确，但改共享代码会影响主责的交接链路，收益低于纯测试。已知局限保留并写入报告：`EXCHANGE.json` 自身不在哈希清单内，只能靠 `source_report` 身份相等来约束。
- 测 `orchestrate.py` 对 `data/`、`work/` 的路径约束：有价值但范围较小，且与主责的矩阵、224 的部署结构测试重叠度高。
- 修改主责的三项修复（fixed-MD SHA、UID/GID、健康检查）：已被主责实现并有测试，重复修改易冲突，也不增加独立验证。

## 后果

- 接收端错误路径可在 CI 的 contracts 作业中离线执行，不依赖 Docker。
- 测试锁定了 `ARTIFACT_HASH_MISMATCH`、`A_REPORT_IDENTITY_MISMATCH` 等错误消息片段，若后续重构措辞会误报，需要同步更新。
- 测试证明的是当前分支的接收端行为，不证明 B12 远端执行、不替代 B 侧签收。

## 边界

- 不签 B12、不代写任何远端回包、不冒用他人身份
- 不合并共同 PR、不创建或移动 `v0.9-rc`、不 push `main`
- 不修改分配主机的 doctor 内存阈值
