#!/usr/bin/env python3
"""Generate the default Amap frontend patch for the running TeslaMate version.

The Amap tile layer, WGS-84 -> GCJ-02 marker correction, and Leaflet attribution
prefix are one version-specific frontend patch. This script detects the Compose
TeslaMate image, exports the upstream app-*.js from the container, and calls the
version-specific patch generator. Generated upstream-compiled assets stay local
and are git-ignored.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO_ROOT / "assets"

# Every entry must keep the generator's upstream SHA-256 check. The source asset
# and Compose image are version-specific; do not reuse one generator across
# minor TeslaMate releases.
VERSIONS = {
    "4.5.0": {
        "image": "teslamate/teslamate:4.5.0",
        "asset": "app-50251e2ae44831f4771df63f9253c265.js",
        "container_asset": "/opt/app/lib/teslamate-4.5.0/priv/static/assets/app-50251e2ae44831f4771df63f9253c265.js",
        "generator": "scripts/patch_teslamate_amap.py",
    },
    "4.6.0": {
        "image": "teslamate/teslamate:4.6.0",
        "asset": "app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js",
        "container_asset": "/opt/app/lib/teslamate-4.6.0/priv/static/assets/app-c9f306ee3b4e19b1dbbcd6e8eb5f5f86.js",
        "generator": "scripts/patch_teslamate_amap_4_6_0.py",
    },
}


def read_compose_image(compose_file: Path) -> str:
    text = compose_file.read_text(encoding="utf-8")
    match = re.search(r"teslamate/teslamate:([0-9]+\.[0-9]+\.[0-9]+)", text)
    if not match:
        raise SystemExit("Compose 文件中未找到 teslamate/teslamate 镜像 tag。")
    return f"teslamate/teslamate:{match.group(1)}"


def compose_base_cmd(compose_file: Path) -> list[str]:
    return ["docker", "compose", "-f", str(compose_file)]


def running_image(service: str, compose_file: Path, project_dir: Path) -> str:
    result = subprocess.run(
        compose_base_cmd(compose_file) + ["images", "--format", "json", service],
        cwd=project_dir,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode == 0 and result.stdout.strip():
        line = result.stdout.splitlines()[0]
        image_match = re.search(r'"Image"\s*:\s*"([^"]+)"', line)
        if image_match:
            return image_match.group(1)
    return ""


def docker_cp(container: str, source: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["docker", "cp", f"{container}:{source}", str(target)], check=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compose-file", required=True, help="TeslaMate Compose file")
    parser.add_argument("--service", default="teslamate", help="Compose service name")
    parser.add_argument("--out-dir", default=str(ASSETS_DIR), help="local generated assets directory")
    parser.add_argument("--json", action="store_true", help="print resolved patch paths as JSON")
    args = parser.parse_args()

    compose_file = Path(args.compose_file).resolve()
    if not compose_file.is_file():
        raise SystemExit(f"找不到 Compose 文件：{compose_file}")
    project_dir = compose_file.parent
    out_dir = Path(args.out_dir).resolve()

    compose_image = read_compose_image(compose_file)
    version = compose_image.split(":", 1)[1]
    entry = VERSIONS.get(version)
    if entry is None:
        raise SystemExit(
            f"TeslaMate {version} 尚未验证高德前端补丁；不要把 4.5.0/4.6.0 补丁套到新版本。"
        )

    container_image = running_image(args.service, compose_file, project_dir)
    if container_image and container_image.split("@", 1)[0] != compose_image:
        raise SystemExit(f"Compose 镜像为 {compose_image}，运行中容器为 {container_image}；请先执行 docker compose up -d。")

    services = subprocess.run(
        compose_base_cmd(compose_file) + ["config", "--services"],
        cwd=project_dir,
        text=True,
        capture_output=True,
        check=True,
    )
    if args.service not in services.stdout.splitlines():
        raise SystemExit(f"Compose 服务 {args.service} 不存在。")

    inspect = subprocess.run(
        compose_base_cmd(compose_file) + ["ps", "-q", args.service],
        cwd=project_dir,
        text=True,
        capture_output=True,
        check=True,
    )
    container_id = inspect.stdout.strip()
    if not container_id:
        raise SystemExit("TeslaMate 容器未运行，请先执行 docker compose up -d。")

    native = out_dir / entry["asset"].replace(".js", "-original.js")
    patched = out_dir / entry["asset"].replace(".js", "-amap.js")
    docker_cp(container_id, entry["container_asset"], native)

    generator = REPO_ROOT / entry["generator"]
    subprocess.run(
        [sys.executable, str(generator), str(native), str(patched)],
        cwd=REPO_ROOT,
        check=True,
    )

    # Keep a local copy readable only by the deploy user/root; do not publish it.
    os.chmod(native, 0o400)
    os.chmod(patched, 0o400)

    if args.json:
        import json

        print(json.dumps({
            "version": version,
            "compose_image": compose_image,
            "asset": entry["asset"],
            "native": str(native),
            "patched": str(patched),
            "patched_sha256": sha256(patched),
        }, ensure_ascii=False))
    else:
        print(f"generated={patched}")


if __name__ == "__main__":
    main()
