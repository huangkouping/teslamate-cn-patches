# 变更记录

## 未发布

- 新增 TeslaMate **4.6.0** 高德底图前端补丁脚本 `scripts/patch_teslamate_amap_4_6_0.py`：基于官方 4.6.0 前端资源 SHA-256 校验，包装高德 xyz 瓦片、处理 WGS-84 → GCJ-02 标记纠偏，并清空 Leaflet 署名前缀。
- 新增 `nginx/teslamate-amap-4.6.0.conf.example`：Nginx 只做 4.6.0 前端资源的精确 alias，不再用 `sub_filter` 替换 OSM 瓦片或署名。
- 新增 `docs/amap-frontend-patch.md`：记录版本核对、补丁生成、Nginx 配置、浏览器验收和升级到更新版本时的锚点复核流程。
- 将高德底图、GCJ-02 坐标纠偏和 Leaflet 署名清理明确为默认前端补丁；新增自动识别 Compose 镜像版本、导出原生 JS 并生成补丁副本的脚本，整合安装与 Nginx 配置会自动接入对应版本 alias。

## v1.3.0（2026-12-28）

验证组合：TeslaMate **4.6.0** + `teslamate-chinese-dashboards` **1.14.0** + Grafana **13.4.1**
（上一代 4.5.0 + 1.13.0 仍可使用，本次没有破坏性变更。）

### 新增

- **镜像换代自动导入面板**：新增 `scripts/dashboard_sync.py`。用 `docker inspect` 读 grafana 容器的镜像 tag，与状态文件比对，变了才把镜像里的 `/dashboards`、`/dashboards_internal` 导出并覆盖导入，导入全部成功后写回状态。挂在自愈脚本前，5 分钟内自愈到底。
- **新面板自动归类**：`scripts/nav_definition.py` 新增 `AUTO_RULES` 与 `auto_category()`，`category(uid)` 扩展为 `category(uid, title="")`。显式 uid 表优先，查不到时按标题关键词归入电池 / 充电统计 / 行程轨迹 / 驾驶与能耗 / 车况，兜底进车况；只传 uid 不传标题时行为与旧版一致（未知 uid 仍不打标签）。
- **归类结果可见**：`reapply_grafana_customizations.py` 结尾打印自动归类明细（面板标题 → 分类 → 命中关键词），方便复核。
- **自愈带上同步**：`install-navigation-selfheal.sh` 生成的单元把工作目录设为 Compose 目录，并追加 `--sync-dashboards`。

### 更新

- 安装器默认版本：`install-from-zero.sh` 拉 `teslamate/teslamate:4.6.0`；`install-integrated.sh` 锁定中文版仪表盘 `v1.14.0`，版本检查接受 4.6.0 与 4.5.0。
- 文档同步：`README.md`、`docs/compatibility.md`、`docs/upgrading.md`、`docs/installation.md`、`docs/first-install.md`、`docs/grafana-patches.md` 全部改为 4.6.0 / v1.14.0 基线，并补充“镜像换代后不用手工导入 JSON”。

### 说明

- 4.6.0 / 1.14.0 这次**没有新增仪表盘**：面板文件集合与 1.13.0 完全一致，变化在面板内部和后端（电池健康读新车可用容量、能效新增充电次数/充入电量/分车速能耗、行程统计按行程 ID 区分连续行程、充电详情按相数分组、足迹新增“显示到访城市”、起止点合并为单条 position、Grafana 13.4.1 安全修复、支持 PostgreSQL 19）。所谓“新标签”其实是 1.13 时代就存在、之前没进菜单的排障页，本次仍然不进菜单。
- 当时高德底图前端资源补丁严格锁 TeslaMate 4.5.0；4.6.0 的独立前端补丁在后续版本补充。

## v1.2.3 及更早

见 [Releases](https://github.com/huangkouping/teslamate-cn-patches/releases)。
