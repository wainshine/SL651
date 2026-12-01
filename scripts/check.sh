#!/usr/bin/env bash
# SL651 本地门禁（TST-14）：与 CI 使用同一条命令，运行 sl651-toolkit 全部 12 个测试套件。
#
# 用法：
#   bash scripts/check.sh          # 在仓库任意目录执行均可（脚本自定位到仓根）
#   bash scripts/check.sh --help   # 透传 run_all.py 的参数
#
# 退出码：0 = 全部套件通过；非 0 = 透传 python3 tests/run_all.py 的退出码（有套件失败）。
set -euo pipefail

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT/sl651-toolkit"

exec python3 -B tests/run_all.py "$@"
