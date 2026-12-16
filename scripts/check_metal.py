# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mlx; sys_platform == 'darwin' and platform_machine == 'arm64'"]
# ///
"""Run with uv run scripts/check_metal.py on Apple Silicon."""
import platform
import sys
from importlib.metadata import version

if sys.platform != "darwin" or platform.machine() != "arm64":
    sys.exit("Ce test nécessite macOS et Python arm64 natif (sans Rosetta).")

import mlx.core as mx

if not mx.metal.is_available():
    sys.exit("Metal indisponible pour MLX.")

mx.set_default_device(mx.gpu)
print(f"MLX {version('mlx')} | Metal disponible | {mx.default_device()}")
a = mx.ones((2048, 2048), dtype=mx.float32)
b = a @ a
mx.eval(b)
if not mx.all(b == 2048).item():
    sys.exit("Échec du contrôle numérique.")
print("OK — multiplication 2048 × 2048 sur GPU, résultat vérifié.")
