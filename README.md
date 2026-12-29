# 👏 欢迎特斯拉 X/S 车主加入车友群

## 小红书搜索：**TXC特斯拉ModelX&S车友会**

![TXC 特斯拉 Model X/S 车友会小红书](docs/images/1-1.jpg)

---

# TeslaMate CN Patches

面向中国用户的 TeslaMate 二次优化补丁。它建立在 TeslaMate 官方项目之上，并整合指定版本的中文 Grafana 仪表盘与默认高德前端补丁：**官方 TeslaMate 安装完成后，只需运行本仓库的一次整合安装即可**。

> 本仓库不包含车辆数据、账号、域名、令牌、私钥、数据库备份或地址库内容。下方效果图来自真实界面，公开使用前请自行确认其中位置与车辆信息是否适合公开。

## 先理解三者关系

| 层级 | 项目 | 作用 |
| --- | --- | --- |
| 1 | [TeslaMate 官方](https://github.com/teslamate-org/teslamate) | 采集车辆状态、行程、充电和位置，提供原生网页。必须先安装。 |
| 2 | [Grafana 中文版仪表盘](https://github.com/wjsall/teslamate-chinese-dashboards) | 为 TeslaMate 数据库提供中文分析仪表盘。必须在官方 TeslaMate 可用后安装。 |
| 3 | **本仓库** | 优化中国地图跳转、原生控制台菜单、默认高德底图与坐标纠偏、Grafana 导航、分类、空数据提示和升级恢复。 |

安装关系为：**官方 TeslaMate → 本仓库的一次整合安装（中文版仪表盘 + 中文/Grafana 补丁 + 默认高德前端补丁）**。

## 一分钟开始（全新服务器）

```bash
curl -fsSL https://raw.githubusercontent.com/huangkouping/teslamate-cn-patches/main/scripts/install-from-zero.sh | sudo bash
```

一条命令装完：Docker 环境、官方 TeslaMate 4.6.0、中文版仪表盘、6 项分类导航、导航自愈定时器（重启后自动恢复；镜像换代自动导入新面板、新面板自动归类，无需再配置）。想分步看过程见 [从零开始](docs/first-install.md)。

## 版本与下载

当前稳定版：[**v1.3.0**](https://github.com/huangkouping/teslamate-cn-patches/releases/tag/v1.3.0)。版本历史与变更说明见 [Releases](https://github.com/huangkouping/teslamate-cn-patches/releases)。

> v1.2.2 起，安装脚本会自动装好导航自愈定时器，**重启 Grafana 不会再退回默认导航**。
> v1.3.0 起，自愈同时负责“镜像换代自动导入面板”与“新面板自动归类”，升级镜像也不用再手工导出/导入 JSON。

## 当前支持与维护策略

当前已在以下组合完整验证：

- 本补丁：**v1.3.0**
- TeslaMate 官方：**4.6.0**（4.5.0 仍可继续使用）
- `teslamate-chinese-dashboards`：**v1.14.0**（v1.13.0 仍可继续使用）
- Grafana：13.4.1（随 v1.14.0 附带）

详见 [兼容性与版本策略](docs/compatibility.md)。高德底图提供版本专用前端补丁：4.5.0 与 4.6.0 分别有独立脚本、SHA-256 校验和 Nginx 示例；通用菜单、位置跳转与 Grafana 补丁的支持范围也以该页面为准。

TeslaMate 和 Grafana 都会持续演进，升级可能改变前端结构、面板 UID 或仪表盘标题。本仓库会跟踪上游版本变动并同步修订补丁；升级前请阅读 [升级说明](docs/upgrading.md)，升级后按“验证清单”检查。新出现的仪表盘会默认保留，随后可补充分组规则。

## 优化内容

### A. TeslaMate 原生首页与控制台

- 原生控制台菜单中文化，并以“常用、行驶、充电与电池、地点与系统”分组；桌面端以双列展示，避免长菜单超出屏幕。
- 将车辆位置的 Google Maps 跳转改为高德地图，并对中国境内坐标进行 WGS-84 → GCJ-02 转换，避免位置偏移。
- 高德底图、车辆坐标纠偏和 Leaflet 署名清理是默认包含的版本专用前端补丁：仓库提供 TeslaMate 4.5.0 / 4.6.0 的可复现生成脚本，不包含或分发上游编译资源；脚本会校验原文件版本、SHA-256 和压缩锚点，未知版本会拒绝执行。

### B. Grafana 中文版仪表盘

- 共享导航统一放在车/地图/时间等筛选器之前，先导航、后筛选。
- 所有仪表盘分为“车况、行程轨迹、驾驶与能耗、充电统计、电池”五个分类，另加首页与帮助；保留原有页面，不删除数据分析页面。
- 长菜单按整块分组分两列展示（驾驶 / 能耗+里程、充电 / 费用），短菜单保留紧凑单列；窄屏自动退回单列并允许标题换行。
- “帮助”本身不跳转，点击后显示三个外部资源：TeslaMate官方、Grafana 中文版仪表盘、全中文版补丁。
- 概览页的能耗与行驶里程卡片标明“当前时段”；筛选范围内没有行程时显示“暂无行驶数据”，避免被误认为系统故障。
- 导航与分类写在数据库里，重启后自动恢复：安装时即装好自愈定时器（默认 5 分钟一轮），无需手工配置；追求重启零等待可用“零窗口”模式，详见 [导航持久化说明](docs/grafana-navigation-persistence.md)。
- 镜像换代自动导入面板：自愈每轮先比对 grafana 容器的镜像 tag，变了就把镜像里的面板导出并覆盖导入（`scripts/dashboard_sync.py`），再重打分类。所以升级只改 compose 的 tag，面板不会停在旧版本。
- 新面板自动归类：`nav_definition.py` 里除了显式 uid 表，还有一套按标题关键词的规则（电池/充电/行程/驾驶/车况），上游新增页面不用手工补 uid 就会自动归入合适分类；归类结果打印在自愈日志里，命中不理想时把 uid 写进显式表即可固定。

## 安装：给首次使用者的完整步骤

**还没有安装 TeslaMate？** 请先阅读并完成 [从零开始：官方 TeslaMate + 中文优化](docs/first-install.md)。该页把官方基础部署、首次 Tesla 授权和本仓库的一次整合安装串成完整流程。

**最简单的方式：一条命令。** 自动完成 Docker 环境、官方 TeslaMate 4.6.0、中文版仪表盘、6 项分类导航、默认高德底图/坐标纠偏补丁、导航自愈定时器；全新服务器无需输入任何密码（自动生成并在结尾打印）。

```bash
curl -fsSL https://raw.githubusercontent.com/huangkouping/teslamate-cn-patches/main/scripts/install-from-zero.sh | sudo bash
```

脚本会自动生成并保存密钥、启动官方 TeslaMate 4.6.0、迁移中文版并应用补丁、生成默认高德前端补丁、装好导航自愈；最后只需在网页完成 Tesla 账号授权。详见 [从零开始说明](docs/first-install.md)。

### 先选你的情况（只走一条路径）

| 你的情况 | 最短正确路径 |
| --- | --- |
| 从未安装 TeslaMate | 按 [从零开始安装](docs/first-install.md) 的一条命令完成基础服务、中文版和补丁安装。 |
| 已有官方 TeslaMate，且版本为 4.6.0（或 4.5.0） | 跳到下方“第 1、2 步”，运行整合安装。 |
| 已有官方 TeslaMate，但不是 4.6.0 / 4.5.0 | 先按 [升级说明](docs/upgrading.md) 升级到**已验证的 4.6.0**，确认服务正常后再运行整合安装。 |
| 已有中文版仪表盘或补丁环境 | 不要重建数据库；先确认 TeslaMate 是 4.6.0，`git pull` 后重跑整合安装器，同步 Grafana 补丁和默认高德前端补丁。 |

不要直接追逐“最新”标签：上游发布新版本后，先等待本仓库的兼容性页面和 Release 明确列出支持版本，避免前端地图补丁或仪表盘 UID 不匹配。

### 第 0 步：确认基础服务已正常

先完成 [TeslaMate 官方部署](https://docs.teslamate.org/docs/installation/docker)，并确认能打开 TeslaMate 网页、数据库持续写入数据。**无需单独安装中文版仪表盘**：下一步的整合脚本会锁定 v1.14.0 并调用其官方迁移入口。

如果前两层任一层尚不可用，请先修复它；本仓库不替代它们。

### 第 1 步：下载本仓库

在运行 Nginx、TeslaMate 与 Grafana 的服务器上执行：

```bash
sudo mkdir -p /opt/teslamate-cn-patches
sudo git clone https://github.com/huangkouping/teslamate-cn-patches.git /opt/teslamate-cn-patches
cd /opt/teslamate-cn-patches
```

没有 Git 时，先安装 Git，或在 GitHub 页面下载 ZIP 后解压到同一目录。

### 第 2 步：一次整合安装中文版仪表盘与 Grafana 优化

脚本会先将官方 Grafana 迁移为已验证的中文版仪表盘 v1.14.0，再备份并应用本仓库的 Grafana 分类、导航和概览提示；同时为当前已验证版本生成高德前端补丁并接入 Nginx。它不修改 TeslaMate、PostgreSQL 或车辆数据。

```bash
cd /opt/teslamate-cn-patches
sudo bash scripts/install-integrated.sh --compose-file /opt/teslamate/compose.yml
```

上面的路径是本仓库“一条命令从零安装”所创建的固定路径，可直接复制，**不需要填写任何内容**。如果你原来使用官方教程部署在别的目录，请把参数换成那个 Compose 文件的真实路径；例如先进入保存 `compose.yml` 的目录并执行 `pwd`，再把输出目录加上 `/compose.yml`。一键安装已经自动执行过本步骤，不需要再执行一次。

必须填写 `--compose-file`，安装器会先验证其中使用的是已支持的 TeslaMate 4.6.0（或 4.5.0），避免把未验证版本直接迁移。运行中会安全地询问 Grafana 管理员密码；密码不会写入仓库或命令历史。标准 Nginx 部署也会自动备份、注入、测试并重载；若服务器有多个站点配置，只需补充 `--nginx-config` 并填写实际的 Nginx 站点配置文件路径。

### 第 3 步：浏览器补丁已在仓库中

克隆完成后，`assets/` 中的两个浏览器补丁已经在目标目录，**不需要再次复制同名文件**。继续执行下一步的 Nginx 注入即可。

### 第 4 步：让 Nginx 向页面注入补丁

打开自己现有的 TeslaMate HTTPS 站点配置，参考 [Nginx 示例](nginx/teslamate-cn-patches.conf.example)。只合并其中的静态脚本 `location` 和 `sub_filter` 片段，**不要覆盖**自己的域名、证书、密码、访问限制或 `proxy_pass`。详细的、可直接验收的步骤见 [安装说明](docs/installation.md)。

完成后检查并重载：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

### 第 5 步：验证

1. 原生 TeslaMate：控制台菜单应中文分组；位置图标应打开高德地图。
2. Grafana：导航位于筛选器前（首页 / 车况 / 行程轨迹 / 驾驶与能耗 / 充电统计 / 电池 / 帮助）；“帮助”点击后出现三项菜单。
3. 打开一张行驶/充电相关页面：长菜单应显示为两列。
4. 概览页在最近时间范围内无行程时，能耗/行驶里程应显示“暂无行驶数据”。
5. 高德地图：右下角显示“© 高德地图”，放大地图后仍为高德，车辆标记无明显漂移。

如果未生效，先强制刷新或使用无痕窗口；其次检查 Nginx 配置是否已注入两个 JavaScript 文件。

### 第 6 步：导航自愈（安装时已自动完成）

整合安装会自动装好 `teslamate-cn-nav.timer`：开机 2 分钟后首跑，之后每 5 分钟一轮，只在导航被镜像覆盖时才写库。校验：

```bash
systemctl list-timers 'teslamate-cn-nav*'
journalctl -u teslamate-cn-nav.service -n 20 --no-pager   # 已生效时应是 changed=0
```

不想装：`--skip-navigation-selfheal`。想要重启**零等待**（关掉镜像的文件提供器，代价是镜像升级不再带来新官方面板）：见 [导航持久化说明](docs/grafana-navigation-persistence.md) 的方案 B。

## 升级后如何恢复

1. 按官方与中文版仪表盘各自的升级说明完成升级。
2. 确认 TeslaMate、Grafana 和数据库均正常启动。
3. 更新本仓库：`git pull`。
4. 重新执行一次整合脚本；如前端菜单未显示，再检查第 4 步的 Nginx 注入。
5. 如已启用自愈定时器：`systemctl start teslamate-cn-nav.service` 立即重刷一遍，无需等下一轮。
6. 参照 [升级与回归验证](docs/upgrading.md) 逐项检查。面板导入与分类不用手工做：改完 compose 的镜像 tag 后，自愈定时器会在下一轮（默认 5 分钟）自动同步面板并重打分类；想立刻生效就 `systemctl start teslamate-cn-nav.service`。

## 效果图

### 原生首页与地图

![原生首页与高德地图](docs/images/01-native-home.png)

### 原生控制台分组

![原生控制台双列分组](docs/images/02-native-menu.png)

### Grafana：概览页面

![Grafana 概览](docs/images/08-grafana-overview.png)

## 目录说明

- `assets/`：浏览器端 UI、导航排序/分列与帮助菜单补丁。
- `nginx/`：Nginx 合并示例。
- `scripts/`：`nav_definition.py` 是导航结构与自动归类规则的唯一权威定义；`dashboard_sync.py` 负责镜像换代时自动导入面板；另有分类打标、共享导航、幂等自愈、重启持久化、面板快照，以及 TeslaMate 4.5.0 / 4.6.0 高德底图的可重复执行脚本。
- `docs/`：详细安装、Grafana 脚本、导航持久化、升级与验证说明。

## 贡献与安全

欢迎提交可复用改进。请勿提交数据库导出、车辆地址/行程截图、域名、IP、令牌、私钥、密码或现网完整配置。新增菜单请按照实际使用逻辑归入现有分类；分类与顶栏结构统一在 `scripts/nav_definition.py` 里改。

## 许可证

[MIT License](LICENSE)。本许可证只覆盖本仓库自行编写的脚本、配置示例与文档；TeslaMate、Grafana 及中文版仪表盘仍遵循各自的上游许可证。

## 项目统计

[![Stars](https://img.shields.io/github/stars/huangkouping/teslamate-cn-patches?style=flat-square&label=收藏)](https://github.com/huangkouping/teslamate-cn-patches/stargazers)
[![Forks](https://img.shields.io/github/forks/huangkouping/teslamate-cn-patches?style=flat-square&label=派生)](https://github.com/huangkouping/teslamate-cn-patches/network/members)
[![Downloads](https://img.shields.io/github/downloads/huangkouping/teslamate-cn-patches/total?style=flat-square&label=发行附件下载)](https://github.com/huangkouping/teslamate-cn-patches/releases)

> 上述为 GitHub 公开统计，不代表实际安装或活跃用户数。Raw 文件下载及订阅刷新不计入发行附件下载量。本统计面板不向安装脚本或模块添加设备追踪。
