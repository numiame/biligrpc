"""
Proto compilation script.
Compiles .proto files from grpc_api/ into Python stubs in app/proto/.
"""
import subprocess
import sys
from pathlib import Path

PROTO_ROOT = Path(__file__).resolve().parent.parent.parent / "grpc_api"
OUT_DIR = Path(__file__).resolve().parent / "proto"

# Proto files to compile
PROTO_FILES = [
    "bilibili/app/dynamic/v2/dynamic.proto",
    "bilibili/app/playurl/v1/playurl.proto",
    "bilibili/metadata/metadata.proto",
    "bilibili/metadata/device/device.proto",
    "bilibili/metadata/network/network.proto",
    "bilibili/metadata/locale/locale.proto",
    "bilibili/metadata/fawkes/fawkes.proto",
    "bilibili/metadata/restriction/restriction.proto",
    "bilibili/metadata/parabox/parabox.proto",
    "bilibili/app/archive/middleware/v1/preload.proto",
    "bilibili/dagw/component/avatar/v1/avatar.proto",
    "bilibili/dagw/component/avatar/v1/plugin.proto",
    "bilibili/dagw/component/avatar/common/common.proto",
    "bilibili/pagination/pagination.proto",
]


def compile_protos():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Find all proto dirs needed for imports
    proto_paths = set()
    for pf in PROTO_FILES:
        full = PROTO_ROOT / pf
        if not full.exists():
            print(f"[WARN] Proto file not found, skipping: {pf}")
            continue
        proto_paths.add(str(PROTO_ROOT))

    # Compile each proto
    for pf in PROTO_FILES:
        full = PROTO_ROOT / pf
        if not full.exists():
            continue

        cmd = [
            sys.executable, "-m", "grpc_tools.protoc",
            f"--proto_path={PROTO_ROOT}",
            f"--python_out={OUT_DIR}",
            f"--grpc_python_out={OUT_DIR}",
            str(full),
        ]
        print(f"Compiling {pf}...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"  ERROR: {result.stderr}")
        else:
            print(f"  OK")

    # Create __init__.py files in generated subdirectories
    for dirpath in OUT_DIR.rglob("*"):
        if dirpath.is_dir():
            init = dirpath / "__init__.py"
            if not init.exists():
                init.touch()

    # Fix relative imports in generated files (protobuf generates absolute imports
    # that won't work with our package structure). We'll use a simpler approach:
    # Add the proto output dir to sys.path at runtime instead.
    print(f"\nDone. Generated stubs in {OUT_DIR}")


if __name__ == "__main__":
    compile_protos()
