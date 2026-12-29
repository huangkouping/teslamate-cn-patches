# 升级与回归验证

## 先确定要升级到哪里

当前补丁验证组合为 TeslaMate **4.6.0** 与中文版仪表盘 **v1.14.0**（上一代 4.5.0 + v1.13.0 组合仍可用）。如果你是从较旧官方 TeslaMate 接入本补丁，应先把官方镜像改为 `teslamate/teslamate:4.6.0`，再执行：

```bash
# 一键从零安装用户直接使用这个固定目录：
cd /opt/teslamate
docker compose pull
docker compose up -d
docker compose ps
```

如果你的旧部署不在 `/opt/teslamate`，请进入保存 `compose.yml` 的实际目录后再执行以上命令；不要把示例路径原样复制到旧部署中。

确认 TeslaMate、数据库和 Grafana 都处于运行状态后，再运行本仓库的整合安装器。整合安装器会重新生成当前版本默认高德前端补丁（高德瓦片、GCJ-02 坐标纠偏、Leaflet 署名清理），并在可自动识别 Nginx 站点时写入对应 alias。不要使用未在 [兼容性说明](compatibility.md) 标明的“latest”或更高版本。

TeslaMate 和 Grafana 镜像升级不会直接修改容器外的本仓库脚本；但上游页面结构、前端文件名及仪表盘标题可能变动，仍需验证。

## 升级前

1. 备份数据库和现有 Nginx 配置。
2. 记录当前镜像版本。
3. 确认自定义脚本放在容器外目录，不在容器文件系统中直接修改。

## 升级后检查

1. 原生 TeslaMate：打开控制台、检查中文菜单、高德跳转、高德底图和车辆坐标位置。
2. Grafana：确认面板数量随镜像变化（自愈会按 tag 自动导入），不需要手工导出 JSON。
3. Grafana：确认导航位置、排序和两列菜单正常；`journalctl -u teslamate-cn-nav.service -n 20` 里能看到自动同步与自动归类的输出。
4. 检查 Nginx 错误日志与浏览器控制台。
5. 若前端菜单不再匹配，先停用注入脚本，保留原始功能，再按新版本修订补丁。

## 原生地图的重要说明

中国地图瓦片、GCJ-02 坐标转换和 Leaflet 署名前缀都需要修改 TeslaMate 的版本相关前端组件。切勿把某一版本已编译的 `app-*.js` 直接复制到另一版本；版本适配应以可审查的补丁/脚本方式单独发布。

4.5.0 与 4.6.0 的高德补丁脚本、SHA-256 校验和 Nginx 示例分别维护，详见 [高德底图前端补丁说明](amap-frontend-patch.md)。升级到更新版本后，先移除旧版本的高德前端 `location` alias，让页面先回到官方 JS；再核对新 JS 文件名、哈希和压缩锚点，按新版本重新生成补丁并合并新的 Nginx 示例。不要继续沿用旧版本的补丁副本、旧 Nginx `sub_filter` 瓦片替换规则。
