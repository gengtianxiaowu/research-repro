"""Build deterministic standalone skill and portable plugin ZIPs from reviewed files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "research-repro"
SKILL = PLUGIN / "skills" / "research-repro"


def inputs():
    paths = ["SKILL.md", "LICENSE", "agents/openai.yaml",
             "scripts/repro_doctor.py", "scripts/scaffold.py"]
    for folder in ("references", "assets"):
        paths.extend(sorted(p.relative_to(SKILL).as_posix() for p in (SKILL / folder).glob("*.md")))
    for rel in paths:
        path = SKILL / rel
        if path.is_symlink() or path.resolve() != SKILL.resolve() / rel:
            raise ValueError(f"Unsafe package path: {rel}")
    return paths


def archive(path, files):
    with ZipFile(path, "w") as z:
        for name, source in sorted(files.items()):
            info = ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError(f"Damaged archive {path.name}")
    return sha256(path.read_bytes()).hexdigest()


def build(output):
    manifest = PLUGIN / "plugin.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    if len(version.split(".")) != 3 or not all(s.isdigit() for s in version.split(".")):
        raise ValueError("Expected a numeric release version")
    output.mkdir(parents=True, exist_ok=True)
    skill = {"research-repro/" + rel: SKILL / rel for rel in inputs()}
    plugin = {"skills/" + name: source for name, source in skill.items()}
    plugin["plugin.json"] = manifest
    plugin["LICENSE"] = ROOT / "LICENSE"
    sums = []
    for kind, contents in (("plugin", plugin), ("skill", skill)):
        path = output / f"research-repro-{kind}-v{version}.zip"
        sums.append(f"{archive(path, contents)}  {path.name}")
    (output / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode("ascii"))
    print("\n".join(sums))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    build(parser.parse_args().output)
