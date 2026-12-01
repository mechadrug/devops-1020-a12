# E13–E14 个人实验报告

丁宏业 · 231880397 · A12 · A 轨道 · 2026-12-01

状态：本人个人合同测试、检测回归与四服务个人验证已完成；个人 PR 与真实 CI 见文末。B12 签收、共同 PR 合并和 `v0.9-rc` 都不属于本人执行范围，本报告不替代它们，也不把候选写成已发布。

## 身份与版本

- A12 集成仓库：https://github.com/mechadrug/devops-1020-a12
- 个人分支：`codex/e13-e14-231880397`
- 起点：`df325896301f761ea549d071a84b87a487ed9bbf`（已合并 PR18 与 PR21 的 `main`）
- 本人代码提交：`a212bdbdc7171a6b5d494433e1ce794ecfe06c24`（新增接收端交换合同测试，7 项）
- 教学镜像：`course-e11e12:231880397`，实际 ID `sha256:b4d6ece7a201b8f09554695ec4b6697cdb254945e62e04e219e40ee1f4c922b3`，在本机目录由 `run_e11e12.py build` 重新构建得到
- 服务器：`/root/231880397/e13-e14/buildchecker`；宿主 2 CPU / 3.5 GiB 内存 / Docker 29.1.3 / Compose 2.40.3；以 root 登录，故 `E14_UID:E14_GID=0:0`，Docker socket 组 121
- 共享 A12 交换项目由王备中 231880138 维护：`prepare_a12_project.py` 在本机重放得到 base `892e18910c27f2f1f5a105880c1f4e36c79f9494`、target `9c312e412e6c3efb3dbed3b3fd4db50afccfb52e`，与其报告一致。这是他的项目历史，不是本人的开发贡献。

### 与说明文档的一处差异

说明文档给的克隆命令是 `git clone --branch codex/e13-e14-231880138`。该分支已由 PR18 合入 `main`，`main` 另包含 PR21。本人从 `main` 克隆是为了在最新共同基线上工作，避免落后 19 个提交；`f8f23ec2ebe7eff7adb37b437e1005458039524b..df32589` 的差异只有文档与李玄同的测试文件，功能源码未变。

## 本人贡献

新增 `labs/e13e14/tests/test_exchange_231880397.py`，7 项接收端交换合同测试；未修改任何功能代码。

1. 清单逐文件重算 SHA 通过后才允许导入报告；改动文件字节即被拒绝，错误信息带清单路径。
2. 清单项 `../` 逃逸交换目录时被拒绝。
3. 清单声称的 `source_report` 与 A 原报告身份不一致时以 `A_REPORT_IDENTITY_MISMATCH` 拒绝。`EXCHANGE.json` 自身不在哈希清单内，身份相等是唯一约束。
4. 清单 `target_commit` 与 A 报告不一致时被拒绝。
5. 拒绝路径不得留下可被 B 误用的 `received-fixed-md.json`，但必须留下 FAILED `receipt.json` 作为证据。
6. 校验成功时 `received-fixed-md.json` 保留 A 的 job/trace/URI/SHA，与 `make_handoff` 输出一致。
7. `receipt.artifacts` 覆盖本次写出的每个文件（receipt 自身除外）且 SHA 可复核；输出目录已存在时拒绝复用并保留现场。

为什么不是重复：主责的 10 项覆盖生产者 `handoff_a_to_b`、`fixed_report` 传输摘要与 `service.py` 修复边界；李玄同的 9 项覆盖生产者 URI 逃逸、摘要格式与 Compose 结构。接收端 `consume_on_b.py` 此前无测试，而 B12 的回包签收正建立在这个函数上。

## 执行记录

| 步骤 | 命令 | 实际结果 |
|---|---|---|
| 构建镜像 | `python3 run_e11e12.py build` | 退出 0；`course-e11e12:231880397`，ID `sha256:b4d6ece7…` |
| E11–E12 契约回归 | `python3 run_e11e12.py test` | 13 项全部通过 |
| 课堂样例 | `python3 run_e11e12.py prepare` | 退出 0，生成 `data/integration-sample` |
| 重建 A12 项目 | `python3 labs/e13e14/prepare_a12_project.py` | 退出 0；base/target 与主责报告一致 |
| E13–E14 测试套件 | `PYTHONPATH=labs/e13e14 python3 -B -m unittest discover -s labs/e13e14/tests -p 'test_*.py'` | 26 项全部通过（主责 10 + 李玄同 9 + 本人 7） |
| 个人检测回归 | `python3 run_e11e12.py run --request data/e13-a12-policy/request-e11-a.json --out work/e13-personal-A-01` | SUCCEEDED，详见下节 |
| 四服务启动 | `docker compose -f labs/e13e14/compose.yaml -p e14-231880397 up -d --wait` | 四角色全部 healthy；端口 18281–18284 |
| 五阶段 E2E | `python3 labs/e13e14/orchestrate.py --request data/e13-a12-policy/request-e12.json --out work/e14-personal-01` | SUCCEEDED，详见下节 |
| 四角色日志 | `docker compose … logs --no-color > work/e14-personal-services.log` | 16 行，四角色各带本人 job/trace |
| 日志扫描 | `python3 labs/e13e14/scan_runtime_logs.py work/e14-personal-01 work/e14-personal-services.log` | 退出 0；172 个文本文件，0 命中，0 错误 |
| 环境自检 | `python3 scripts/doctor.py` | 退出 1，"环境自检：1 个必需项未满足"（旧 doctor 的 4 GiB 内存阈值），保留为宿主容量限制，未改阈值 |
| 关闭本人项目 | `docker compose … down` | 只删除 `e14-231880397`；共享 `127.0.0.1:8081/health` 仍返回 200 |

## 个人检测回归

- 输出目录：`work/e13-personal-A-01`，退出 0
- job `job-8ac1385061b34ce5bf0aa1e14e5a5e18`，trace `trace-0b39990b67f9431a9ee66eff6488e094`
- target `9c312e412e6c3efb3dbed3b3fd4db50afccfb52e`（= 交换项目 target）
- 阶段：`full-check` → `incremental-check`，同一 job/trace
- 发现：3 项 MISSING（`main.o←config.h`、`helper.o←a12_policy.h`、`helper.o←policy_value.h`）+ 1 项 REDUNDANT（`main.o←unused.h`）
- 产物清单 93 项，逐项重算 SHA256：缺失 0，不一致 0

## 四服务个人验证

- 项目：`e14-231880397`；镜像 `sha256:b4d6ece7…`；端口 18281（buildchecker）/18282（echecker）/18283（draft）/18284（mdfixer），全部绑定 `127.0.0.1`
- 启动前后均以 `ps --format json` 取样，四角色 `running` + `healthy`；运行结束后再次 `up -d --wait` 仍全 healthy
- 五阶段 job `job-4e0adab5a1f64948a5b0f10b018754ba`，trace `trace-2525e05fa29540819e94daa040c62ead`，阶段 `draft → full-check → incremental-check → repair → recheck`
- 报告摘要 `7f19e04f86fd73a6f7845146f5dbeb732b368d05486edfe3f2e4c4a342dd60df` 即 `work/e14-personal-01/incremental/incremental-check.json` 的 SHA256，repair 请求使用当次摘要
- 补丁 `dacc722cb13eb548ff7580c66a2442c78e92b91159ce67c5de1f15e51276f830`；`accepted=true`，8 项检查（patch_applies / makefile_only / recipes_unchanged / declarations_preserved / build / test / header_change / no_missing）全为 true
- 复检 `remaining_missing=0`；结果清单 182 项，重算 SHA256 缺失 0、不一致 0
- 四角色日志：buildchecker 3 条、echecker 1 条、draft 1 条、mdfixer 1 条，均带同一 job/trace

## 证据目录

- `work/source-sha.txt`（本分支起点 SHA）
- `work/e13-personal-A-01/`、`work/e13-personal-A-01.console.log`
- `work/e14-personal-01/`、`work/e14-personal-01.console.log`
- `work/e14-personal-before.json`、`work/e14-personal-after.json`、`work/e14-personal-compose-config.yaml`
- `work/e14-personal-services.log`、`work/e14-personal-run.log`、`work/run-e14.sh`
- `work/doctor-231880397.log`、`work/run-build.log`、`work/run-test.log`、`work/run-prepare.log`、`work/run-prepare-a12.log`

## 组级证据引用（非本人独立执行）

- C1–C8 完整矩阵、教师三项目、B12 项目运行、受控故障与健康探针：王备中 231880138，见其课程包与 `docs/students/231880138/e13-e14/`
- B12 回包（徐泽宇 241276010）、反向签收与 pipeline 358293（赵远博 231880423）：主责核验，见 `B12回包核验.md` 与 `docs/e13-e14/deadline-status.md`
- 共同 PR：PR18（王备中）与 PR21（李玄同）；本人只提交个人测试与个人文档，未冒写他人实现

## 未完成与限制

- 本人未执行 B12 远端消费，也未提供 B12 签收；`integration.csv` 中 B 侧状态不属于本人结论
- 共同 PR 已合并；本人个人 PR 的 8 项 CI 全绿，但**尚无同伴正式 Review**，本人不自行合并；不创建或移动 `v0.9-rc`
- 分配主机 3.5 GiB 内存低于旧 doctor 的 4 GiB 阈值，本人未修改阈值或把环境自检写成通过
- 四服务使用课程固定样例；A/B 实际项目的四服务结果引用主责证据，不冒充本人运行
- 接收端测试只锁定当前错误消息片段，若重构措辞需同步更新

## 个人 PR 与 CI

PR：https://github.com/mechadrug/devops-1020-a12/pull/22（`open`，base `main`；截至本报告提交时无同伴 Review，CI 全绿）

分支 head `649e2ce0f044cda9d66b4449afc002411d209a71`（本人测试 + 三份个人文档）的 8 项检查全部成功，push 与 pull_request 各触发 4 个 workflow：

| workflow | push | pull_request |
|---|---|---|
| E7 A quality gate | [46655324788](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655324788) | [46655456616](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655456616) |
| E8–E10 teaching validation | [46655324922](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655324922) | [46655456626](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655456626) |
| E11–E12 integration | [46655324849](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655324849) | [46655456624](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655456624) |
| E13–E14 integration gate（contracts + four-services） | [46655324779](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655324779) | [46655456617](https://github.com/mechadrug/devops-1020-a12/actions/runs/46655456617) |

本人分支不修改任何功能代码，CI 覆盖接口契约、四服务 E2E、密钥扫描与 E7/E8–E10/E11–E12 回归。`649e2ce` 之后的提交只改文档；该提交本身以及后续文档提交的 CI 结果见 PR 页面与课程包 `github/checks-final-*.json`；最终源码快照 SHA 以 `provenance.json` 为准。

推送方式说明：课程服务器到 `github.com` 的 HTTPS 时通时断（多次 `TLS connect error`），本人提交在服务器生成后，经本人电脑上的仓库与 GitHub 账号 `r4df1sh423` 推送；提交作者仍为 `231880397 <231880397@localhost>`。

## 复现命令

```bash
SID=231880397
mkdir -p /root/$SID/e13-e14 && cd /root/$SID/e13-e14
git clone https://github.com/mechadrug/devops-1020-a12.git buildchecker
cd buildchecker && git switch -c codex/e13-e14-$SID
git config --local user.name "$SID" && git config --local user.email "$SID@localhost"
python3 run_e11e12.py build && python3 run_e11e12.py test && python3 run_e11e12.py prepare
python3 labs/e13e14/prepare_a12_project.py
mkdir -p work && git rev-parse HEAD > work/source-sha.txt
python3 run_e11e12.py run --request data/e13-a12-policy/request-e11-a.json --out work/e13-personal-A-01 \
  > work/e13-personal-A-01.console.log 2>&1
export E14_ROOT=$PWD E14_IMAGE=$(docker image inspect "course-e11e12:$SID" --format '{{.Id}}')
export E14_UID=$(id -u) E14_GID=$(id -g) E14_DOCKER_GID=$(stat -c %g /var/run/docker.sock)
export E14_BUILDCHECKER_PORT=18281 E14_ECHECKER_PORT=18282 E14_DRAFT_PORT=18283 E14_MDFIXER_PORT=18284
docker compose -f labs/e13e14/compose.yaml -p "e14-$SID" up -d --wait
python3 labs/e13e14/orchestrate.py --request data/e13-a12-policy/request-e12.json --out work/e14-personal-01
docker compose -f labs/e13e14/compose.yaml -p "e14-$SID" logs --no-color > work/e14-personal-services.log
docker compose -f labs/e13e14/compose.yaml -p "e14-$SID" down
python3 labs/e13e14/scan_runtime_logs.py work/e14-personal-01 work/e14-personal-services.log
```
