"""构建最新的网页界面，并启动现有的应用服务器。"""
from pathlib import Path
import shutil
import subprocess
import sys


def main() -> None:
    root = Path(__file__).resolve().parent
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if npm is None:
        raise SystemExit("请先安装 Node.js，再运行网页入口。")
    frontend = root / "frontend"
    if not (frontend / "node_modules").is_dir():
        print("正在安装前端依赖…", flush=True)
        subprocess.run([npm, "ci"], cwd=frontend, check=True)
    print("正在构建最新网页…", flush=True)
    subprocess.run([npm, "run", "build"], cwd=frontend, check=True)
    print("网页入口：http://127.0.0.1:8000（等待后端启动完成后访问）", flush=True)
    # 沿用项目在 Windows 下可用的 selector 事件循环启动入口。
    subprocess.run([sys.executable, "-m", "app.server"], cwd=root, check=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from exc
    except KeyboardInterrupt:
        pass
