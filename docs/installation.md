# 安装说明

本仓库是 TeslaMate 官方部署之后的整合补丁层：它会在一次脚本运行中调用中文版仪表盘的官方迁移入口，并继续应用本仓库的优化。顺序是：**TeslaMate 官方 → 本仓库整合安装（中文版仪表盘 + 补丁）**。

安装前先阅读 [兼容性与版本策略](compatibility.md)，确认自己的版本在支持范围内。

## 0. 安装前检查

- TeslaMate 与 Grafana 已正常运行，且通过 Nginx 对外提供服务。
- 服务器具备 `git`、`python3`、Nginx；若要使用高德底图补丁，还需要 Docker Compose。
- 先备份当前 Nginx 配置。不要把域名、证书、密码、令牌或数据库备份提交到本仓库。

## 1. 获取补丁

```bash
sudo git clone https://github.com/huangkouping/teslamate-cn-patches.git /opt/teslamate-cn-patches
cd /opt/teslamate-cn-patches
```

以后更新本补丁：

```bash
cd /opt/teslamate-cn-patches
sudo git pull
```

仓库中的 `assets/` 文件已经在目标目录内，**不需要再次用 `install` 复制同名文件**。

## 2. 一次整合安装中文版仪表盘与 Grafana 补丁

以下脚本锁定中文版仪表盘 **v1.14.0**，调用其官方 `migrate-from-official.sh` 将已有官方 Grafana 迁移为中文版，再调用本仓库脚本应用菜单分类、导航和概览空数据提示。迁移脚本会备份 Compose 配置；本仓库脚本会把仪表盘定义备份到 `./backups`。

如果曾在 Grafana 手工修改过仪表盘，请先通过「仪表盘 → ⋮ → Export」导出 JSON；中文版迁移会加载自己的仪表盘定义，手工改动不应只依赖脚本备份。

```bash
cd /opt/teslamate-cn-patches
sudo bash scripts/install-integrated.sh --compose-file /opt/teslamate/compose.yml
```

`/opt/teslamate/compose.yml` 是本仓库一键从零安装生成的固定位置，直接复制即可；一键安装用户不需要再次运行本命令。若你的 TeslaMate 是以前按官方教程在其他目录部署的，请将该路径替换为该部署实际使用的 `compose.yml`：进入该文件所在目录，执行 `pwd`，将输出目录加上 `/compose.yml`。

`--compose-file` 不能省略：安装器会据此检查 TeslaMate 是否为已验证的 **4.6.0**（或 4.5.0）。两者都不是时，先按 [升级说明](upgrading.md) 升级到 4.6.0，再重新运行。不要只因看到上游有更高版本就直接升级；新版本必须先在本仓库的兼容性页面与 Release 中列为已支持。运行中输入 Grafana 管理员密码即可；密码只在当前进程内使用，不写入文件。检测到标准 Nginx 单站点配置时，脚本会自动备份、写入补丁、执行 `nginx -t` 并重载；有多个站点时按提示增加 `--nginx-config` 并填写实际站点配置文件的路径。

若中国大陆服务器不能直连 GitHub 或 Docker Hub，请先配置可用代理/镜像加速，再执行脚本；不要让脚本在网络失败时混用不同版本的镜像与 SQL。

## 3. 注入浏览器补丁

在现有 HTTPS `server` 块中按 [Nginx 示例](../nginx/teslamate-cn-patches.conf.example) 合并两部分：

1. 两个静态 JavaScript 路由；
2. TeslaMate 的 `location /` 以及 Grafana 的 `location /grafana/` 中的 `sub_filter` 注入片段。

不要直接覆盖你的 `server_name`、TLS 证书、Basic Auth、`proxy_pass` 或访问控制。保存后：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

浏览器强制刷新后，TeslaMate 的控制台菜单应中文分组，车辆位置图标应跳转高德地图；Grafana 应显示分组导航。

## 4. 单独重跑 Grafana 分类和导航（仅在升级/修复时需要）

脚本会调用 Grafana API，并在 `./backups` 生成运行前备份。以下命令假设 Grafana 在宿主机 `127.0.0.1:3000`。如果不是，请通过 `GRAFANA_URL` 指定可访问的 Grafana 地址。

```bash
cd /opt/teslamate-cn-patches
export GRAFANA_PASSWORD='你的 Grafana 管理员密码'
# 如有需要，例如：export GRAFANA_URL='http://127.0.0.1:3000'

python3 scripts/tag_grafana_categories.py --backup-dir ./backups
python3 scripts/sync_grafana_navigation.py --backup-dir ./backups
python3 scripts/patch_overview_empty_state.py --backup-dir ./backups
```

## 5. 可选：TeslaMate 高德底图

> 高德底图是**手动可选步骤**。前面的 `install-integrated.sh` 只会安装中文菜单、Grafana 导航和自愈定时器，不会自动生成或 alias 高德前端补丁。

高德底图是版本专用补丁。脚本先校验官方前端资源的 SHA-256 和压缩锚点；不匹配时会拒绝执行。详细原理、验收和升级流程见 [高德底图前端补丁说明](amap-frontend-patch.md)。

下面命令里有两个目录，不要混淆：

- **仓库目录**：`/opt/teslamate-cn-patches`，存放补丁脚本、Nginx 示例和文档；
- **Compose 目录**：保存 `compose.yml` 或 `docker-compose.yml` 的目录，例如一键安装的 `/opt/teslamate`，现网旧部署可能是 `/opt/teslamate-chinese`。

补丁产物默认放在仓库的 `assets/` 目录；这些 `app-*.js` 已被 `.gitignore` 忽略，不要提交到 GitHub。

### 5.1 导出容器内的原生 JS

先进入 Compose 目录，确认实际文件名是 `compose.yml` 还是 `docker-compose.yml`，再用 Docker Compose 把官方原生 JS 复制到仓库 `assets/`。服务名按 Compose 文件为 `teslamate`；路径中的 TeslaMate 版本目录以容器内实际路径为准。

TeslaMate **4.5.0**：

```bash
cd /opt/teslamate
ls -1 compose.yml docker-compose.yml 2>/dev/null
sudo docker compose cp teslamate:/opt/app/lib/teslamate-4.5.0/priv/static/assets/app-50251e2ae44831f4771df63f9253c265.js \
  /opt/teslamate-cn-patches/assets/app-50251e2ae44831f4771df63f9253c265-original.js
```

TeslaMate **4.6.0**：

```bash
cd /opt/teslamate
ls -1 compose.yml docker-compose.yml 2>/dev/null
sudo docker compose cp teslamate:/opt/app/lib/teslamate-4.6.0/priv/static/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js \
  /opt/teslamate-cn-patches/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-original.js
```

> `docker compose cp` 必须在 Compose 目录内执行；如果文件不在当前目录，或 Compose 项目由其他文件指定，可显式加上 `-f compose.yml` 或 `-f docker-compose.yml`。

### 5.2 生成高德补丁 JS

回到仓库目录，运行对应版本的补丁脚本：

**4.5.0：**

```bash
cd /opt/teslamate-cn-patches
python3 scripts/patch_teslamate_amap.py \
  ./assets/app-50251e2ae44831f4771df63f9253c265-original.js \
  ./assets/app-50251e2ae44831f4771df63f9253c265-amap.js
```

**4.6.0：**

```bash
cd /opt/teslamate-cn-patches
python3 scripts/patch_teslamate_amap_4_6_0.py \
  ./assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-original.js \
  ./assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-amap.js
```

### 5.3 配置 Nginx

把对应版本 Nginx 示例中的单个 `location` 合并进现有 HTTPS `server` 块：

- 4.5.0：[teslamate-amap-4.5.0.conf.example](../nginx/teslamate-amap-4.5.0.conf.example)
- 4.6.0：[teslamate-amap-4.6.0.conf.example](../nginx/teslamate-amap-4.6.0.conf.example)

示例里的 alias 指向仓库 `assets/`。如果你的补丁产物放在其他自定义目录（例如现网 `/opt/teslamate-chinese/customizations/`），要把 `alias` 路径改成那个目录下的实际文件。

4.6.0 不需要再用 Nginx `sub_filter` 替换 OSM 瓦片或署名；瓦片、GCJ 纠偏和 Leaflet 前缀都在前端补丁中处理。

检查并重载：

```bash
sudo nginx -t && sudo systemctl reload nginx
```

不要上传 `app-*-original.js` 或生成的 `app-*-amap.js` 到 GitHub；它们属于上游编译资源。升级 TeslaMate 后，应删除生成文件、移除该 Nginx `location`，然后按新版本重新核对锚点并更新脚本。

## 6. 验收清单

1. TeslaMate 控制台：中文分组、双列菜单正常；位置图标进入高德地图且定位无偏移。
2. TeslaMate 地图（若执行第 5 步的可选高德底图）：右下角显示“© 高德地图”，放大后的地图仍为高德，车辆标记无明显漂移。
3. Grafana：导航在车/地图/时间等筛选器之前（首页 / 车况 / 行程轨迹 / 驾驶与能耗 / 充电统计 / 电池 / 帮助）；桌面端长菜单为两列，手机端单列。
4. 点击“帮助”：显示三个外部链接；按钮自身不直接跳转。
5. 概览页在选定时间范围无行程时，三张卡片显示“暂无行驶数据”。

若未生效，先使用无痕窗口或强制刷新；随后检查 Nginx 错误日志，以及 `/teslamate-cn-ui.js`、`/grafana-nav-order.js` 是否返回 HTTP 200。
