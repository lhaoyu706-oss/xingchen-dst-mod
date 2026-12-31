#!/usr/bin/env python3
"""Build DST SCML assets with native, official, or Parallels backends."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as ET


DEFAULT_MOD_TOOLS_ROOTS = [
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Don't Starve Mod Tools\mod_tools"),
    Path(r"D:\Program Files (x86)\Steam\steamapps\common\Don't Starve Mod Tools\mod_tools"),
    Path.home()
    / "Library"
    / "Application Support"
    / "Steam"
    / "steamapps"
    / "common"
    / "Don't Starve Mod Tools"
    / "mod_tools",
]
DEFAULT_VM_NAME = "Windows 11"
DEFAULT_VM_MOD_TOOLS_ROOT = (
    r"C:\Program Files (x86)\Steam\steamapps\common\Don't Starve Mod Tools\mod_tools"
)


def add_native_options(
    parser: argparse.ArgumentParser,
    *,
    restrict_texture_format: bool = True,
) -> None:
    parser.add_argument(
        "--max-texture-size",
        type=int,
        default=2048,
        help="Maximum native atlas size. Defaults to 2048.",
    )
    texture_format_options: dict[str, object] = {
        "default": "bc3",
        "help": "Atlas format. The native backend supports bc3 and argb.",
    }
    if restrict_texture_format:
        texture_format_options["choices"] = ["bc3", "argb"]
    parser.add_argument("--textureformat", **texture_format_options)
    parser.add_argument("--square", action="store_true", help="Force square native atlases.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile DST SCML assets with native Python or official Mod Tools."
    )
    parser.add_argument(
        "--backend",
        choices=["auto", "native", "official", "parallels"],
        default="auto",
        help=(
            "Compiler backend. Auto uses official Mod Tools on Windows and the native "
            "Python compiler elsewhere."
        ),
    )
    parser.add_argument(
        "--mod-tools-root",
        type=Path,
        default=None,
        help="Path to a local Mod Tools mod_tools directory.",
    )
    parser.add_argument(
        "--scml-exe",
        type=Path,
        default=None,
        help="Path to local scml.exe. Defaults to DST_SCML_EXE or Mod Tools.",
    )
    parser.add_argument(
        "--python-exe",
        type=Path,
        default=None,
        help="Path to the Mod Tools Python 2.7 executable.",
    )
    parser.add_argument(
        "--buildanimation-script",
        type=Path,
        default=None,
        help="Path to official buildanimation.py.",
    )
    parser.add_argument(
        "--vm-name",
        default=os.environ.get("DST_MOD_TOOLS_VM", DEFAULT_VM_NAME),
        help=f"Parallels VM name. Defaults to {DEFAULT_VM_NAME!r}.",
    )
    parser.add_argument(
        "--vm-mod-tools-root",
        default=os.environ.get("DST_VM_MOD_TOOLS_ROOT", DEFAULT_VM_MOD_TOOLS_ROOT),
        help="Windows mod_tools path inside the Parallels VM.",
    )
    parser.add_argument(
        "--start-vm",
        action="store_true",
        help="Start or resume the Parallels VM when the parallels backend is selected.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the selected backend and command without executing it.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser(
        "build", aliases=["pack"], help="Compile or pack one .scml file."
    )
    build_parser.add_argument("source", type=Path, help="Path to the .scml file.")
    build_parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory that will receive anim/<name>.zip.",
    )
    add_native_options(build_parser)

    compile_parser = subparsers.add_parser(
        "compile",
        help="Compile an intermediate zip containing build.xml and animation.xml.",
    )
    compile_parser.add_argument("source", type=Path, help="Path to the intermediate .zip.")
    compile_parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory that will receive anim/<name>.zip.",
    )
    compile_parser.add_argument("--scale", type=float, default=1.0)
    compile_parser.add_argument("--platform", default="opengl")
    compile_parser.add_argument("--hardalphatextureformat", default="bc1")
    compile_parser.add_argument("--force", action="store_true")
    compile_parser.add_argument("--skipantialias", action="store_true")
    compile_parser.add_argument("--ignoreexceptions", action="store_true")
    # The official Windows buildanimation.py accepts formats beyond the native
    # backend's bc3/argb set, so preserve the original unrestricted CLI here.
    add_native_options(compile_parser, restrict_texture_format=False)
    return parser.parse_args()


def resolve_existing_path(candidate: Path | None, env_name: str) -> Path | None:
    if candidate is not None:
        candidate = candidate.expanduser()
        if candidate.exists():
            return candidate
        raise FileNotFoundError(f"{candidate} does not exist.")
    env_value = os.environ.get(env_name)
    if env_value:
        path = Path(env_value).expanduser()
        if path.exists():
            return path
        raise FileNotFoundError(f"{path} does not exist. Fix {env_name}.")
    return None


def resolve_mod_tools_root(candidate: Path | None) -> Path:
    resolved = resolve_existing_path(candidate, "DST_MOD_TOOLS_ROOT")
    if resolved is not None:
        return resolved
    for path in DEFAULT_MOD_TOOLS_ROOTS:
        expanded = path.expanduser()
        if expanded.is_dir():
            return expanded
    tried = "\n".join(f"- {path.expanduser()}" for path in DEFAULT_MOD_TOOLS_ROOTS)
    raise FileNotFoundError(
        "Could not locate Don't Starve Mod Tools. Pass --mod-tools-root or set "
        f"DST_MOD_TOOLS_ROOT.\nTried:\n{tried}"
    )


def resolve_scml_exe(candidate: Path | None, mod_tools_root: Path) -> Path:
    resolved = resolve_existing_path(candidate, "DST_SCML_EXE")
    if resolved is not None:
        return resolved
    path = mod_tools_root / "scml.exe"
    if path.is_file():
        return path
    raise FileNotFoundError(
        f"scml.exe not found under {mod_tools_root}. The macOS Mod Tools package is partial; "
        "use --backend native or --backend parallels."
    )


def resolve_python_exe(candidate: Path | None, mod_tools_root: Path) -> Path:
    resolved = resolve_existing_path(candidate, "DST_MOD_TOOLS_PYTHON")
    if resolved is not None:
        return resolved
    path = mod_tools_root / "buildtools" / "windows" / "python27" / "python.exe"
    if path.is_file():
        return path
    raise FileNotFoundError(f"Mod Tools python.exe not found under {mod_tools_root}")


def resolve_buildanimation_script(candidate: Path | None, mod_tools_root: Path) -> Path:
    resolved = resolve_existing_path(candidate, "DST_BUILDANIMATION_PY")
    if resolved is not None:
        return resolved
    path = mod_tools_root / "tools" / "scripts" / "buildanimation.py"
    if path.is_file():
        return path
    raise FileNotFoundError(f"buildanimation.py not found under {mod_tools_root}")


def default_output_dir(source: Path) -> Path:
    return source.parent.parent / "data"


def normalize_output_dir(source: Path, output_dir: Path | None) -> Path:
    output = (output_dir or default_output_dir(source)).expanduser()
    if output.suffix.lower() == ".zip":
        raise ValueError(f"{output} looks like a zip file path. The output must be a directory.")
    return output.resolve()


def ensure_source_suffix(path: Path, suffix: str) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Input file not found: {resolved}")
    if resolved.suffix.lower() != suffix:
        raise ValueError(f"Expected a {suffix} file, got {resolved.name}")
    return resolved


def run_command(command: list[str], cwd: Path, dry_run: bool) -> int:
    print(f"cwd: {cwd}")
    print(f"cmd: {subprocess.list2cmdline(command)}")
    if dry_run:
        return 0
    return subprocess.call(command, cwd=str(cwd))


def validate_final_zip(final_zip: Path, require_anim: bool) -> None:
    if not final_zip.is_file():
        raise FileNotFoundError(f"Compiler did not produce the final anim zip: {final_zip}")
    with zipfile.ZipFile(final_zip) as zf:
        names = {name.lower() for name in zf.namelist()}
    required = {"build.bin"}
    if require_anim:
        required.add("anim.bin")
    if not any(name.startswith("atlas-") and name.endswith(".tex") for name in names):
        required.add("atlas-*.tex")
    missing = sorted(required - names)
    if missing:
        raise ValueError(f"Compiled zip is missing required entries: {', '.join(missing)}")


def intermediate_has_animation(source: Path) -> bool:
    with zipfile.ZipFile(source) as zf:
        names = {name.lower(): name for name in zf.namelist()}
        animation_entry = names.get("animation.xml")
        if animation_entry is None:
            return False
        return ET.fromstring(zf.read(animation_entry)).find("anim") is not None


def validate_official_build_options(args: argparse.Namespace) -> None:
    if args.textureformat != "bc3" or args.max_texture_size != 2048 or args.square:
        raise ValueError(
            "Official scml.exe does not expose texture format, atlas size, or square-atlas "
            "arguments. Use the native backend or compile the generated intermediate zip."
        )


def native_module():
    try:
        from scml_native_tool import build_scml, compile_intermediate
    except ImportError as exc:
        raise RuntimeError(
            f"Native SCML backend is unavailable: {exc}. Install Pillow with "
            "`python -m pip install Pillow`, or use --backend parallels."
        ) from exc
    return build_scml, compile_intermediate


def native_build(args: argparse.Namespace) -> int:
    source = ensure_source_suffix(args.source, ".scml")
    output_dir = normalize_output_dir(source, args.output_dir)
    print("backend: native")
    print(f"source: {source}")
    print(f"output_dir: {output_dir}")
    if args.dry_run:
        return 0
    build_scml, _compile_intermediate = native_module()
    intermediate, final_zip = build_scml(
        source,
        output_dir,
        texture_format=args.textureformat,
        max_texture_size=args.max_texture_size,
        square=args.square,
    )
    validate_final_zip(final_zip, require_anim=intermediate_has_animation(intermediate))
    print(f"intermediate_zip: {intermediate}")
    print(f"final_zip: {final_zip}")
    return 0


def native_compile(args: argparse.Namespace) -> int:
    source = ensure_source_suffix(args.source, ".zip")
    output_dir = normalize_output_dir(source, args.output_dir)
    if args.textureformat.lower() not in {"bc3", "argb"}:
        raise ValueError("The native backend supports --textureformat=bc3 or argb only.")
    if args.scale != 1.0:
        raise ValueError("The native backend currently supports --scale=1.0 only.")
    if args.platform.lower() != "opengl":
        raise ValueError("The native backend currently supports --platform=opengl only.")
    if args.skipantialias:
        raise ValueError(
            "The native backend does not emit BC1 hard-alpha atlases. Remove --skipantialias "
            "or use an official backend."
        )
    print("backend: native")
    print(f"source: {source}")
    print(f"output_dir: {output_dir}")
    if args.dry_run:
        return 0
    _build_scml, compile_intermediate = native_module()
    final_zip = compile_intermediate(
        source,
        output_dir,
        texture_format=args.textureformat,
        max_texture_size=args.max_texture_size,
        square=args.square,
    )
    validate_final_zip(final_zip, require_anim=intermediate_has_animation(source))
    print(f"final_zip: {final_zip}")
    return 0


def official_build(args: argparse.Namespace) -> int:
    validate_official_build_options(args)
    mod_tools_root = resolve_mod_tools_root(args.mod_tools_root)
    scml_exe = resolve_scml_exe(args.scml_exe, mod_tools_root)
    source = ensure_source_suffix(args.source, ".scml")
    output_dir = normalize_output_dir(source, args.output_dir)
    print("backend: official")
    exit_code = run_command([str(scml_exe), str(source), str(output_dir)], source.parent, args.dry_run)
    if exit_code != 0 or args.dry_run:
        return exit_code
    intermediate = source.with_suffix(".zip")
    final_zip = output_dir / "anim" / f"{source.stem}.zip"
    if not intermediate.is_file():
        raise FileNotFoundError(
            f"scml.exe finished but did not produce the intermediate zip: {intermediate}"
        )
    if not final_zip.is_file():
        raise FileNotFoundError(
            f"scml.exe finished but did not produce the final anim zip: {final_zip}"
        )
    print(f"intermediate_zip: {intermediate}")
    print(f"final_zip: {final_zip}")
    return 0


def official_compile(args: argparse.Namespace) -> int:
    mod_tools_root = resolve_mod_tools_root(args.mod_tools_root)
    python_exe = resolve_python_exe(args.python_exe, mod_tools_root)
    buildanimation_script = resolve_buildanimation_script(args.buildanimation_script, mod_tools_root)
    source = ensure_source_suffix(args.source, ".zip")
    output_dir = normalize_output_dir(source, args.output_dir)
    command = [
        str(python_exe),
        str(buildanimation_script),
        str(source),
        f"--outputdir={output_dir}",
        f"--scale={args.scale}",
        f"--platform={args.platform}",
        f"--textureformat={args.textureformat}",
        f"--hardalphatextureformat={args.hardalphatextureformat}",
    ]
    if args.force:
        command.append("--force")
    if args.square:
        command.append("--square")
    if args.skipantialias:
        command.append("--skipantialias")
    if args.ignoreexceptions:
        command.append("--ignoreexceptions")
    print("backend: official")
    exit_code = run_command(command, source.parent, args.dry_run)
    if exit_code != 0 or args.dry_run:
        return exit_code
    final_zip = output_dir / "anim" / source.name
    if not final_zip.is_file():
        raise FileNotFoundError(
            "buildanimation.py finished but did not produce the final anim zip: "
            f"{final_zip}"
        )
    print(f"final_zip: {final_zip}")
    return 0


def resolve_prlctl() -> str:
    path = shutil.which("prlctl")
    if path is None:
        raise FileNotFoundError("prlctl was not found. Install Parallels command-line tools.")
    return path


def vm_status(prlctl: str, vm_name: str) -> str | None:
    result = subprocess.run([prlctl, "list", "-a"], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    for line in result.stdout.splitlines()[1:]:
        if line.rstrip().endswith(vm_name):
            parts = line.split()
            return parts[1] if len(parts) > 1 else None
    return None


def ensure_vm_running(prlctl: str, vm_name: str, start_vm: bool, dry_run: bool) -> None:
    status = vm_status(prlctl, vm_name)
    if status is None:
        raise FileNotFoundError(f"Parallels VM not found: {vm_name}")
    if status == "running":
        return
    if not start_vm:
        raise RuntimeError(
            f"Parallels VM {vm_name!r} is {status}. Start it first or pass --start-vm."
        )
    command = [prlctl, "start", vm_name]
    print(f"cmd: {subprocess.list2cmdline(command)}")
    if not dry_run and subprocess.call(command) != 0:
        raise RuntimeError(f"Could not start Parallels VM {vm_name!r}.")


def host_to_vm_path(path: Path) -> str:
    resolved = path.expanduser().resolve()
    home = Path.home().resolve()
    try:
        relative = resolved.relative_to(home)
    except ValueError as exc:
        raise ValueError(
            f"Parallels backend requires paths under the macOS home directory {home}: {resolved}"
        ) from exc
    return str(PureWindowsPath(r"C:\Mac\Home", *relative.parts))


def run_parallels(
    prlctl: str,
    vm_name: str,
    windows_command: list[str],
    dry_run: bool,
) -> int:
    command_line = subprocess.list2cmdline(windows_command)
    command = [prlctl, "exec", vm_name, "cmd.exe", "/d", "/s", "/c", command_line]
    print(f"vm_cmd: {command_line}")
    if dry_run:
        return 0
    return subprocess.call(command)


def parallels_build(args: argparse.Namespace) -> int:
    validate_official_build_options(args)
    source = ensure_source_suffix(args.source, ".scml")
    output_dir = normalize_output_dir(source, args.output_dir)
    prlctl = resolve_prlctl()
    ensure_vm_running(prlctl, args.vm_name, args.start_vm, args.dry_run)
    vm_root = PureWindowsPath(args.vm_mod_tools_root)
    command = [
        str(vm_root / "scml.exe"),
        host_to_vm_path(source),
        host_to_vm_path(output_dir),
    ]
    print("backend: parallels")
    exit_code = run_parallels(prlctl, args.vm_name, command, args.dry_run)
    if exit_code != 0 or args.dry_run:
        return exit_code
    intermediate = source.with_suffix(".zip")
    final_zip = output_dir / "anim" / f"{source.stem}.zip"
    if not intermediate.is_file():
        raise FileNotFoundError(f"VM scml.exe did not produce the intermediate zip: {intermediate}")
    validate_final_zip(final_zip, require_anim=intermediate_has_animation(intermediate))
    print(f"intermediate_zip: {intermediate}")
    print(f"final_zip: {final_zip}")
    return 0


def parallels_compile(args: argparse.Namespace) -> int:
    source = ensure_source_suffix(args.source, ".zip")
    output_dir = normalize_output_dir(source, args.output_dir)
    prlctl = resolve_prlctl()
    ensure_vm_running(prlctl, args.vm_name, args.start_vm, args.dry_run)
    vm_root = PureWindowsPath(args.vm_mod_tools_root)
    command = [
        str(vm_root / "buildtools" / "windows" / "python27" / "python.exe"),
        str(vm_root / "tools" / "scripts" / "buildanimation.py"),
        host_to_vm_path(source),
        f"--outputdir={host_to_vm_path(output_dir)}",
        f"--scale={args.scale}",
        f"--platform={args.platform}",
        f"--textureformat={args.textureformat}",
        f"--hardalphatextureformat={args.hardalphatextureformat}",
    ]
    if args.force:
        command.append("--force")
    if args.square:
        command.append("--square")
    if args.skipantialias:
        command.append("--skipantialias")
    if args.ignoreexceptions:
        command.append("--ignoreexceptions")
    print("backend: parallels")
    exit_code = run_parallels(prlctl, args.vm_name, command, args.dry_run)
    if exit_code != 0 or args.dry_run:
        return exit_code
    final_zip = output_dir / "anim" / source.name
    validate_final_zip(final_zip, require_anim=intermediate_has_animation(source))
    print(f"final_zip: {final_zip}")
    return 0


def select_backend(args: argparse.Namespace) -> str:
    if args.backend != "auto":
        return args.backend
    if os.name == "nt":
        # Preserve the original Windows behavior: the default path is always
        # the official toolchain, including its existing missing-tool errors.
        return "official"
    return "native"


def main() -> int:
    args = parse_args()
    try:
        if args.command == "pack":
            args.command = "build"
        backend = select_backend(args)
        handlers = {
            ("native", "build"): native_build,
            ("native", "compile"): native_compile,
            ("official", "build"): official_build,
            ("official", "compile"): official_compile,
            ("parallels", "build"): parallels_build,
            ("parallels", "compile"): parallels_compile,
        }
        return handlers[(backend, args.command)](args)
    except (
        FileNotFoundError,
        ImportError,
        RuntimeError,
        ValueError,
        zipfile.BadZipFile,
        ET.ParseError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
