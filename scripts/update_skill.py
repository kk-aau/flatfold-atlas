"""检查折形谱公开版本，仅在获准时快进干净的官方 Git 克隆。"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://github.com/kk-aau/flatfold-atlas.git"
MODES = ("notify", "auto", "off")
DAY, RETRY = 86400, 900


class Skip(Exception):
    pass


def version(data):
    match = re.fullmatch(rb"([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})\r?\n?", data)
    if not match:
        raise Skip("VERSION 格式无效")
    return tuple(map(int, match.groups()))


def label(v):
    return ".".join(map(str, v))


ENDPOINTS = (
    ("api.github.com", "/repos/kk-aau/flatfold-atlas/contents/VERSION?ref=main",
     "application/vnd.github.raw+json"),
    ("raw.githubusercontent.com", "/kk-aau/flatfold-atlas/main/VERSION", "text/plain"),
)


def latest():
    # Only the public three-component version marker is needed. No private headers.
    for host, path, accept in ENDPOINTS:
        try:
            connection = http.client.HTTPSConnection(host, timeout=3)
            try:
                connection.request("GET", path, headers={
                    "Accept": accept, "User-Agent": "origami-design-version-check",
                })
                res = connection.getresponse()
                if res.status == 200:
                    return version(res.read(64))
                # Do not follow a redirect. Try the other official endpoint only.
            finally:
                connection.close()
        except (OSError, http.client.HTTPException):
            continue
    raise OSError("官方版本端点暂时不可用")


def state_dir():
    key = hashlib.sha256(os.fsencode(os.path.normcase(ROOT))).hexdigest()[:20]
    return Path.home() / ".flatfold-atlas" / key


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(json.dumps(data).encode())
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def load(path):
    try:
        return json.loads(path.read_bytes())
    except (FileNotFoundError, ValueError):
        return None


def git(*args, timeout=5):
    # Suppress inherited Git overrides, URL rewrites, credential prompts and hooks.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https",
               GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")
    cmd = ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "core.fsmonitor=false",
           "-c", "credential.helper=", "-c", "http.followRedirects=false", *args]
    try:
        return subprocess.run(cmd, cwd=ROOT, env=env, check=True,
                              stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=timeout).stdout.rstrip(b"\r\n")
    except (OSError, subprocess.SubprocessError):
        raise Skip(f"Git {args[0]} 未完成，请检查仓库、网络和 Git 状态") from None


def ready():
    meta = ROOT / ".git"
    if not meta.is_dir() or meta.resolve() != meta:
        raise Skip("仅支持独立 Git 克隆，ZIP 或复制安装请手动更新")
    # Allow ordinary clone settings only. In particular, no local includes, filters,
    # custom transports, HTTP options, helpers, or alternate working directories.
    keys = git("config", "--local", "--no-includes", "--name-only", "--list")
    for key in keys.splitlines():
        if not re.fullmatch(rb"(core\.(repositoryformatversion|filemode|bare|logallrefupdates|"
                            rb"symlinks|ignorecase|precomposeunicode|autocrlf|longpaths)|"
                            rb"remote\.origin\.(url|fetch)|branch\.main\.(remote|merge|rebase)|"
                            rb"user\.(name|email))", key):
            raise Skip("含自定义 Git 配置，请手动更新")
    if git("config", "--local", "--get-all", "remote.origin.url") != ORIGIN.encode():
        raise Skip("origin 与官方仓库地址不符")
    if git("symbolic-ref", "-q", "HEAD") != b"refs/heads/main":
        raise Skip("当前分支不是 main")
    if any((meta / name).exists() for name in (
            "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply",
            "rebase-merge", "BISECT_START", "sequencer", "index.lock")):
        raise Skip("仓库有未完成的操作")
    if git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"):
        raise Skip("有本地修改或未跟踪文件")
    if any(not row.startswith(b"H ") for row in git("ls-files", "-v", "-z").split(b"\0") if row):
        raise Skip("索引中有隐藏改动标记")
    return git("rev-parse", "--verify", "HEAD").decode("ascii")


def fetch():
    git("fetch", "--no-tags", "--no-recurse-submodules", "--no-auto-maintenance",
        ORIGIN, "refs/heads/main:refs/remotes/origin/main", timeout=15)
    return git("rev-parse", "--verify", "FETCH_HEAD^{commit}").decode("ascii")


def advance(target):
    old = ready()
    new = fetch()
    if version(git("show", new + ":VERSION")) != target:
        raise Skip("获取的提交与检查到的版本不一致，请稍后重试")
    if git("merge-base", old, new) != old.encode():
        raise Skip("无法快进，请手动核对分支历史")
    if ready() != old:
        raise Skip("检查期间本地提交发生变化")
    git("merge", "--ff-only", "--no-overwrite-ignore", "--no-autostash", new)
    return new[:12]


def run(args):
    folder = state_dir()
    mode_file, cache = folder / "mode.json", folder / "check.json"
    if args.set_mode:
        save(mode_file, args.set_mode)
        cache.unlink(missing_ok=True)
        print("折形谱更新模式已设为", args.set_mode)
        return 0
    mode = load(mode_file)
    if args.startup and mode == "off":
        return 0
    local = version((ROOT / "VERSION").read_bytes())
    now = int(time.time())
    cached = load(cache) if args.startup else None
    if isinstance(cached, dict) and cached.get("local") == label(local) and cached.get("mode") == mode:
        stamp, ttl = cached.get("time"), cached.get("ttl")
        if type(stamp) is int and ttl in (DAY, RETRY) and 0 <= now - stamp < ttl:
            return 0
    record = dict(local=label(local), mode=mode, time=now, ttl=RETRY)
    try:
        try:
            remote = latest()
        except (OSError, http.client.HTTPException):
            if args.startup:
                return 0
            raise Skip("无法连接官方版本服务器，请稍后重试") from None
        if remote > local:
            message = f"折形谱有新版 {label(local)} → {label(remote)}"
            if args.apply or (args.startup and mode == "auto"):
                try:
                    head = advance(remote)
                except Skip as exc:
                    raise Skip(f"{message}，未更新。{exc}") from None
                record["local"] = label(remote)
                print(f"折形谱已更新到 {label(remote)}（{head}），请重新加载技能。")
            else:
                if args.check and mode == "auto":
                    record["mode"] = "check"  # Do not postpone the next automatic update.
                print(message + "。官方 Git 克隆可运行 python -B scripts/update_skill.py --apply，其他安装请手动更新。")
        elif not args.startup:
            print(f"折形谱本地 {label(local)}，官方 main {label(remote)}，无更高版本。")
        record["ttl"] = DAY
    finally:
        try:
            save(cache, record)
        except OSError:
            print("折形谱无法写入检查缓存。")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for action in ("startup", "check", "apply"):
        group.add_argument("--" + action, action="store_true")
    group.add_argument("--set-mode", choices=MODES)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (Skip, OSError, http.client.HTTPException, ValueError, RuntimeError) as exc:
        print("折形谱更新操作未完成。", str(exc) if isinstance(exc, Skip) else type(exc).__name__)
        return 0 if args.startup else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
