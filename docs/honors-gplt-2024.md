# 天梯赛 2024 补采与优秀奖展示

## 已核对的名单

| 口径 | 获奖者/队伍 | 奖项 | 正式名单位置 |
| --- | --- | --- | --- |
| 全国个人奖 | 康丁魁（韶院攻城狮，176 分） | 三等奖 | 全国总决赛 PDF 第 110 页；第 84 页起为个人三等奖 |
| 广东省团队奖 | 韶院攻城狮 | 三等奖 | 分省 PDF 第 16 页；第 15 页起为广东省团队三等奖 |
| 广东省团队奖 | 虚拟程序萌战队 | 三等奖 | 同上 |
| 广东省团队奖 | 混分大队 | 三等奖 | 同上 |

比赛日为 **2024-04-20**，由两份获奖 PDF 第 1 页核实；官方通知发布时间为 **2024-04-30**。全国 PDF 共 112 页、分省 PDF 共 39 页，未检出本校全国团队奖、全国高校奖或广东省高校奖。

团队奖一队一条，各 10 名队员按官方 2024 回溯档案的学校与队伍 ID 核对，不含教练。共 4 条奖项、31 个姓名位置、30 个不同姓名；不根据成绩或排名推算奖项，不自动关联账号。

## 来源与复跑

- [官方获奖 ZIP](https://gpltprod.ptausercontent.com/GPLT11a8a1682be32764.zip)，SHA-256：`e22098a88a41548e7b58acf81265545c241e4de44836bcbad59129d7a717161c`。使用 `unar` 解压中文文件名。
- [官方通知页](https://gplt.patest.cn/notification)及其公开接口 `https://gplt.pintia.cn/api/cached/notifications`，通知 ID `6630ace670f18d0035c8e3f0`。
- [官方 2024 团队回溯页](https://static.pintia.cn/assets/gplt/rank-page-archive-2024/team.html)，队员使用同目录 `data.common.js`、`data.student.js` 核对，只按字面量解析，不执行下载的代码。

导入包为 `data/honors/gplt-2024-import.json`，PDF 与队员来源的哈希、页码、章节保存在 `data/honors/gplt-2024-manifest.json`。缓存文件约定见 `tools/honors/collect-gplt-2024.py` 文件头；复跑：

```sh
python3 tools/honors/collect-gplt-2024.py /path/to/cache data/honors
```

## 优秀奖展示口径

优秀奖保留原始数据和后台审核状态，从公共荣誉接口及个人历史接口过滤，不计入公开数量。当前后台共有 23 条优秀奖；其他等级的奖项沿用既有审核、比赛日期和在校时间规则。

## 验证与上线状态

采集脚本已对真实附件运行，4 条通过后端 `ImportInput` 校验。优秀奖过滤覆盖已关联、未关联、公开与个人接口，后端全量 460 项测试通过。

导入前荣誉数据快照保存在本机 `Backups/sgu-acw-rank/2026-11-06/honors-before-gplt2024-20261106.json`，SHA-256：`a92e7f300d40a8c1adbc9805f5f697b2d8ef0eb2db9cace89db4d1bb34de56da`。该快照包括荣誉记录、用户荣誉资料及公开结果，不是完整数据库备份。

首次部署在 SSH 探测阶段失败，未上传新版；修复流水线的 SSH 主机密钥固定和健康检查等待后部署成功。生产导入结果：2023–2024 共新增 9 条并全部审核公开。导入后生产共 378 条奖项，其中已核实 361、不计入 17、待核实 0；公开接口 338 条，优秀奖 0 条。天梯赛覆盖 2023–2026，共 26 条。导入后荣誉快照保存在本机 `Backups/sgu-acw-rank/2026-11-06/honors-after-gplt2023-2024-20261106.json`，SHA-256：`38e40513edff5b119c06a1dabe298c2481d0eada0fe2b7047b952f88c74f3320`。
