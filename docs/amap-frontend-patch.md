# 高德底图前端补丁说明

TeslaMate 首页地图默认使用 OpenStreetMap。接入高德底图时，不能只在 Nginx 里替换 HTML 文本；需要在版本对应的前端 JS 中同时处理三件事：

1. 把地图 `tileLayer` 的瓦片地址换成高德 xyz 瓦片；
2. 把车辆标记和实时更新标记的 WGS-84 坐标转换为 GCJ-02，否则高德底图上会有定位漂移；
3. 4.6.0 补丁同时去掉 Leaflet 署名前缀，地图右下角只显示“高德地图”；4.5.0 旧补丁未做这一项。

Grafana 面板里的高德瓦片是另一个独立配置，不在本说明范围内。

## 已验证版本

| TeslaMate | 前端资源 | 补丁脚本 | Nginx 示例 |
| --- | --- | --- | --- |
| 4.5.0 | `app-50251e2ae44831f4771df63f9253c265.js` | `scripts/patch_teslamate_amap.py` | `nginx/teslamate-amap-4.5.0.conf.example` |
| 4.6.0 | `app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js` | `scripts/patch_teslamate_amap_4_6_0.py` | `nginx/teslamate-amap-4.6.0.conf.example` |

补丁脚本会先校验上游资源的 SHA-256；版本、哈希或压缩锚点不一致时，脚本会拒绝执行，避免把旧补丁套到新版本上。

## 生成补丁

正常安装时由 `install-integrated.sh` / `configure_nginx.py` 自动调用 `scripts/amap_frontend_patch.py`，根据 Compose 文件识别当前版本，从运行中的容器导出官方原生 JS 并生成补丁副本。不要直接修改容器内文件。

自动命令：

```bash
cd /opt/teslamate-cn-patches
python3 scripts/amap_frontend_patch.py --compose-file /opt/teslamate-chinese/docker-compose.yml --json
```

手动重跑或排查时，可先在 Compose 目录导出原生 JS，再回到仓库目录运行版本专用脚本：

```bash
cd /opt/teslamate   # 或你的实际 Compose 目录，例如 /opt/teslamate-chinese
sudo docker compose cp teslamate:/opt/app/lib/teslamate-4.6.0/priv/static/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js \
  /opt/teslamate-cn-patches/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-original.js

cd /opt/teslamate-cn-patches
python3 scripts/patch_teslamate_amap_4_6_0.py \
  ./assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-original.js \
  ./assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-amap.js
```

`docker compose cp` 必须在 Compose 目录内执行；如果 Compose 文件不在当前目录或项目由其他文件指定，显式加上 `-f compose.yml` 或 `-f docker-compose.yml`。

现网旧部署曾把补丁副本放在 `/opt/teslamate-chinese/customizations/`，文件名后缀为 `-cn.js`；这只是服务器上的存放位置示例，不要求新部署沿用。脚本生成的原生备份和补丁副本都属于上游编译资源，不要提交到 GitHub。

## 配置 Nginx

自动配置会写入当前版本的精确 `location`。手动参考时，把 `nginx/teslamate-amap-4.6.0.conf.example` 中的条目合并到现有 HTTPS `server` 块：

```nginx
location = /assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js {
    alias /opt/teslamate-cn-patches/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86-amap.js;
    default_type application/javascript;
    add_header Cache-Control "no-store";
}
```

alias 路径必须指向你实际生成的补丁文件；若把文件放在自定义目录，就改成那个目录下的实际路径。

检查并重载：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

4.6.0 不再配置 Nginx HTML `sub_filter` 去替换 OSM 瓦片、OSM 署名或 OpenStreetMap 文案。这些替换容易被前端补丁绕过，也会让两套规则互相叠加。

## 验收清单

1. 浏览器强制刷新首页；
2. Network 中地图瓦片请求域名应为 `webrd01.is.autonavi.com`，不应出现 `tile.openstreetmap.org`；
3. 右下角署名应为“© 高德地图”，不应再出现 `Leaflet |`；
4. 车辆标记与实际道路/建筑位置对齐；实时坐标更新后标记位置仍正常；
5. 浏览器控制台无新增 `error` / `warning`；
6. WebSocket `/live/websocket` 返回 `101`，车辆状态可刷新。

## 升级到更新版本时怎么做

1. 先记录当前 TeslaMate 镜像 tag 和首页 HTML 引用的 `app-*.js` 文件名；
2. 升级后导出新的原生 JS，核对 SHA-256 和压缩锚点；
3. 旧补丁脚本不能跨版本直接复用：先复制一份脚本，按新版本重新定位：
   - 两处 `tileLayer:JSON.parse(this.el.dataset.tileLayer)`；
   - 首屏标记坐标拆分；
   - 实时更新标记坐标拆分；
   - Leaflet attribution `prefix`；
4. 本地运行脚本生成补丁，确认锚点都唯一命中；
5. 浏览器验收瓦片域名、署名、标记位置、控制台错误和 WebSocket；
6. 验收通过后，再把脚本、Nginx 示例和文档更新提交到仓库。

## 回退

- 保留原生 JS 备份和 Nginx 配置备份；
- 回退时移除 4.6.0 的 `location` alias，让 Nginx 重新使用容器内官方 JS；
- 不要通过把 TeslaMate 版本回滚当作前端问题的修复手段。
