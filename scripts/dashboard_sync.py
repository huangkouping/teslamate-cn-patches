#!/usr/bin/env python3
"""镜像换代时把中文版仪表盘的新面板自动同步进 Grafana（幂等）。

为什么需要它：为了让导航分类不被镜像覆盖，安装时会把 Grafana 的 dashboard
provider 指向一个空目录，面板只从数据库读取。代价是——只改 compose 里的镜像
tag，Grafana 不会自己多出新面板。本脚本把这一步自动化：

1. 用 docker inspect 读出当前 grafana 容器的镜像 tag；
2. 与状态文件（默认 customizations/dashboards-synced.txt）比对，tag 没变就直接退出；
3. tag 变了才临时 docker create 一个容器，把镜像里的 /dashboards 与
   /dashboards_internal 导出到 customizations/dashboard-<tag>/；
4. 逐个覆盖导入 Grafana，成功后写回状态文件。

所以把它挂在自愈脚本前面，以后改 compose tag → 5 分钟内面板自动就位，
再接着重打分类，全程无需人工导入。

用法：
    GRAFANA_PASSWORD=... python3 scripts/dashboard_sync.py \
        --state-file /opt/teslamate-chinese/customizations/dashboards-synced.txt \
        --export-dir /opt/teslamate-chinese/customizations
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import nav_definition as nav

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--url", default=os.getenv("GRAFANA_URL", "http://127.0.0.1:3000"))
parser.add_argument("--user", default=os.getenv("GRAFANA_USER", "admin"))
parser.add_argument("--container", default=os.getenv("GRAFANA_CONTAINER", ""), help="grafana 容器名，留空自动探测")
parser.add_argument("--state-file", default="customizations/dashboards-synced.txt")
parser.add_argument("--export-dir", default="customizations")
parser.add_argument("--force", action="store_true", help="忽略状态文件，强制同步一次")
parser.add_argument("--dry-run", action="store_true", help="只报告会发生什么，不写库")
args = parser.parse_args()


def run(*cmd, check=True):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise SystemExit(f"命令失败：{' '.join(cmd)}\n{result.stderr.strip()}")
    return result.stdout.strip()


def find_container():
    if args.container:
        return args.container
    names = run("docker", "ps", "--filter", "name=grafana", "--format", "{{.Names}}").splitlines()
    if not names:
        raise SystemExit("没有找到正在运行的 grafana 容器")
    return names[0]


def current_tag(container):
    image = run("docker", "inspect", "-f", "{{.Config.Image}}", container)
    return image.rsplit(":", 1)[-1] if ":" in image.rsplit("/", 1)[-1] else "latest", image


def export_from_image(image, target):
    """把镜像里的两个面板目录导到 target；镜像里没有就跳过。"""
    exported = 0
    container_id = run("docker", "create", image)
    try:
        for inner in ("/dashboards", "/dashboards_internal"):
            dest = Path(target) / inner.lstrip("/")
            dest.mkdir(parents=True, exist_ok=True)
            if run("docker", "cp", f"{container_id}:{inner}/.", str(dest), check=False) is None:
                continue
            exported += len(list(dest.glob("*.json")))
    finally:
        run("docker", "rm", "-f", container_id, check=False)
    return exported


def import_dashboards(folder, auth):
    updated = created = failed = 0
    for path in sorted(Path(folder).glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            failed += 1
            continue
        dashboard = raw.get("dashboard", raw)
        dashboard.pop("id", None)
        payload = {"dashboard": dashboard, "overwrite": True, "message": f"auto-import {path.name}"}
        try:
            result = nav.request_json(args.url.rstrip("/") + "/api/dashboards/db", auth, payload, "POST")
        except Exception as exc:  # noqa: BLE001 - 单个面板失败不应中断整批
            print(f"失败 {path.name}: {exc}")
            failed += 1
            continue
        if result.get("status") == "created":
            created += 1
        else:
            updated += 1
    return updated, created, failed


container = find_container()
tag, image = current_tag(container)
state = Path(args.state_file)
previous = state.read_text(encoding="utf-8").strip() if state.exists() else ""

if previous == tag and not args.force:
    print(f"仪表盘已是 {tag}，跳过同步")
    raise SystemExit(0)

print(f"检测到镜像换代：{previous or '(空)'} → {tag}（{image}）")
if args.dry_run:
    print("dry-run：将导出镜像面板并覆盖导入")
    raise SystemExit(0)

auth = nav.basic_auth(args.user, os.environ["GRAFANA_PASSWORD"])
export_root = Path(args.export_dir) / f"dashboard-{tag}"
with tempfile.TemporaryDirectory() as tmp:
    count = export_from_image(image, tmp)
    if count == 0:
        raise SystemExit(f"镜像 {image} 里没有找到面板 JSON，跳过")
    if export_root.exists():
        shutil.rmtree(export_root)
    shutil.copytree(tmp, export_root)
    updated, created, failed = import_dashboards(export_root, auth)

print(f"导出 {count} 个面板到 {export_root}；导入结果：更新 {updated} / 新增 {created} / 失败 {failed}")
if failed == 0:
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(tag + "\n", encoding="utf-8")
    print(f"状态文件已写入 {state}")
else:
    print("有面板导入失败，状态文件未更新，下一轮会重试")
