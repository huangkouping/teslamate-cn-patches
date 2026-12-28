#!/usr/bin/env python3
"""幂等地重新应用 Grafana 中文导航（分类标签 + 共享导航链接）。

分类结构、静音面板、顶栏顺序与自动归类规则都来自 scripts/nav_definition.py
（唯一权威定义），本脚本只负责“读 → 对比 → 只在有差异时写回”，因此可以安全地
交给 systemd 定时器每 5 分钟跑一次（见 scripts/install-navigation-selfheal.sh）。

- 与 tag_grafana_categories.py / sync_grafana_navigation.py 的关系：那两支适合
  一次性安装；本脚本把两件事合并成一次遍历并做幂等判断，供自愈使用。
- 写回时带 folderUid，避免面板从原文件夹掉回 General。
- 静音面板（概览 / 首页 / 状态 / 不完整的数据）会被清掉 nav_* 标签，不进菜单。
- 上游新增、uid 表里还没有的面板，按标题关键词自动归类（见 nav_definition 的
  AUTO_RULES），归类结果会在结尾打印出来，方便人工复核。
- 加 --sync-dashboards 时，会先跑 scripts/dashboard_sync.py：镜像 tag 变了就
  把新面板导进 Grafana，再做分类。这样升级镜像后一条定时任务就能自愈到底。

用法：
    GRAFANA_PASSWORD=... python3 scripts/reapply_grafana_customizations.py --backup-dir ./backups
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import nav_definition as nav

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--url", default=os.getenv("GRAFANA_URL", "http://127.0.0.1:3000"))
parser.add_argument("--user", default=os.getenv("GRAFANA_USER", "admin"))
parser.add_argument("--home-uid", default=os.getenv("GRAFANA_HOME_DASHBOARD_UID", "jchmo4BNRkZz"))
parser.add_argument("--backup-dir", default="./backups")
parser.add_argument("--keep-backups", type=int, default=5, help="保留最近几个备份目录（0 表示不清理）")
parser.add_argument("--dry-run", action="store_true", help="只报告差异，不写回")
parser.add_argument("--quiet", action="store_true", help="只在有改动时输出")
parser.add_argument("--sync-dashboards", action="store_true",
                    help="先按镜像 tag 自动同步面板（scripts/dashboard_sync.py），再归类")
args = parser.parse_args()

if args.sync_dashboards:
    sync_script = Path(__file__).resolve().parent / "dashboard_sync.py"
    if sync_script.exists():
        result = subprocess.run([sys.executable, str(sync_script)], capture_output=True, text=True)
        output = (result.stdout + result.stderr).strip()
        if output:
            print(output)
    else:
        print(f"未找到 {sync_script}，跳过面板同步")

auth = nav.basic_auth(args.user, os.environ["GRAFANA_PASSWORD"])
links = nav.build_links(args.home_uid)

backup = None


def ensure_backup():
    global backup
    if backup is not None:
        return backup
    backup = Path(args.backup_dir) / f"grafana-reapply-{datetime.now():%Y%m%d-%H%M%S}"
    backup.mkdir(parents=True, exist_ok=True)
    if args.keep_backups > 0:
        for stale in sorted(p for p in Path(args.backup_dir).glob("grafana-reapply-*") if p.is_dir())[:-args.keep_backups]:
            shutil.rmtree(stale, ignore_errors=True)
    return backup


changed = 0
counts = {}
for item in nav.fetch_dashboards(args.url, auth):
    uid = item["uid"]
    record = nav.fetch_dashboard(args.url, auth, uid)
    dashboard = record["dashboard"]
    original = json.dumps({k: dashboard.get(k) for k in ("tags", "links")}, ensure_ascii=False, sort_keys=True)

    tag = nav.category(uid, dashboard.get("title", ""))
    counts[tag or "(无菜单)"] = counts.get(tag or "(无菜单)", 0) + 1
    tags = [t for t in dashboard.get("tags", []) if not t.startswith("nav_")]
    if tag:
        tags.append(tag)
    dashboard["tags"] = tags
    dashboard["links"] = [dict(link) for link in links]

    if json.dumps({k: dashboard.get(k) for k in ("tags", "links")}, ensure_ascii=False, sort_keys=True) == original:
        continue
    if args.dry_run:
        changed += 1
        continue
    (ensure_backup() / f"{uid}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    nav.save_dashboard(args.url, auth, record, dashboard, "Reapply shared navigation")
    changed += 1

summary = "changed={} total={} ".format(changed, sum(counts.values()))
summary += " ".join(f"{k[4:] if k.startswith('nav_') else k}={v}" for k, v in sorted(counts.items()))
if changed or not args.quiet:
    print(summary + (f" backup={backup}" if backup else (" (dry-run)" if args.dry_run else "")))

if nav.AUTO_LOG:
    print("自动归类（按标题关键词）：")
    for entry in nav.AUTO_LOG:
        print(f"  {entry['title']} → {entry['tag']}（命中 {entry['keyword']}）")
