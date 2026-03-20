import os
from pathlib import Path

PROTO_DIR = Path("app/proto")

print(f"Walking {PROTO_DIR}...")
count = 0
for root, dirs, files in os.walk(PROTO_DIR):
    init_file = Path(root) / "__init__.py"
    if not init_file.exists():
        print(f"Creating {init_file}")
        init_file.touch()
        count += 1

print(f"Created {count} __init__.py files.")
