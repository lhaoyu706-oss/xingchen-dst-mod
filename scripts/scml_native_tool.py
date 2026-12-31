#!/usr/bin/env python3
"""Pure-Python SCML and intermediate animation compiler for DST."""

from __future__ import annotations

import io
import math
import struct
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - dependency message
    raise ImportError("Pillow is required. Install it with: python -m pip install Pillow") from exc

try:
    from tex_atlas_tool import (
        BBox as AtlasBBox,
        PackedImage,
        Placement,
        bleed_transparent_pixels,
        build_argb_ktex,
        build_atlas_image,
        build_dxt5_ktex,
        expand_with_border,
        next_power_of_two,
        try_insert_image,
    )
except ImportError as exc:  # pragma: no cover - script should live beside tex_atlas_tool.py
    raise ImportError("Could not import tex_atlas_tool.py from the scripts directory.") from exc


FRAME_RATE = 40
FRAME_MILLIS = 1000 // FRAME_RATE
BUILD_VERSION = 6
ANIM_VERSION = 4
EXPORT_DEPTH = 10.0
ZIP_TIME = (1980, 1, 1, 0, 0, 0)
FACING_SUFFIXES = (
    ("_upside", (1 << 4) | (1 << 5)),
    ("_downside", (1 << 6) | (1 << 7)),
    ("_upleft", 1 << 5),
    ("_upright", 1 << 4),
    ("_downleft", 1 << 7),
    ("_downright", 1 << 6),
    ("_right", 1 << 0),
    ("_down", 1 << 3),
    ("_left", 1 << 2),
    ("_side", (1 << 0) | (1 << 2)),
    ("_45s", (1 << 4) | (1 << 5) | (1 << 6) | (1 << 7)),
    ("_90s", (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3)),
    ("_up", 1 << 1),
)
ALL_FACINGS = sum(1 << index for index in range(8))


class NativeScmlError(ValueError):
    pass


@dataclass(frozen=True)
class SourceImage:
    folder_id: int
    file_id: int
    symbol_name: str
    source_path: Path
    image_name: str
    width: int
    height: int
    pivot_x: float
    pivot_y: float
    png_bytes: bytes


@dataclass(frozen=True)
class MainlineRef:
    timeline: int
    key: int
    z_index: int = 0
    parent: int = -1
    ref_id: int = 0
    abs_x: float = 0.0
    abs_y: float = 0.0
    abs_pivot_x: float | None = None
    abs_pivot_y: float | None = None
    abs_angle: float = 0.0
    abs_scale_x: float = 1.0
    abs_scale_y: float = 1.0
    abs_a: float = 1.0


@dataclass(frozen=True)
class Pose:
    x: float = 0.0
    y: float = 0.0
    pivot_x: float = 0.0
    pivot_y: float = 1.0
    angle_degrees: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    alpha: float = 1.0
    folder_id: int = 0
    file_id: int = 0
    z_index: int = 0
    parent: int = -1
    ref_id: int = 0


@dataclass(frozen=True)
class TimelineKey:
    key_id: int
    time: int
    spin: int
    pose: Pose


@dataclass(frozen=True)
class Timeline:
    timeline_id: int
    name: str
    object_type: str
    keys: tuple[TimelineKey, ...]


@dataclass(frozen=True)
class AnimationSource:
    name: str
    root_name: str
    length: int
    looping: bool
    timelines: tuple[Timeline, ...]
    mainline_refs: dict[tuple[int, int], MainlineRef]
    first_refs: dict[int, MainlineRef]


@dataclass(frozen=True)
class SampledPose:
    pose: Pose
    angle_radians: float
    source: SourceImage | None


@dataclass(frozen=True)
class BoneWorldPose:
    ref_id: int
    parent: int
    x: float
    y: float
    scale_x: float
    scale_y: float
    angle: float


@dataclass
class AtlasPage:
    boxes: list[AtlasBBox] = field(default_factory=list)
    placements: list[Placement] = field(default_factory=list)


@dataclass(frozen=True)
class AtlasLocation:
    atlas_index: int
    x: int
    y: int
    width: int
    height: int
    atlas_width: int
    atlas_height: int


def _float_attr(node: ET.Element, name: str, default: float) -> float:
    value = node.get(name)
    return default if value is None else float(value)


def _int_attr(node: ET.Element, name: str, default: int) -> int:
    value = node.get(name)
    return default if value is None else int(value)


def _bool_attr(node: ET.Element, name: str, default: bool) -> bool:
    value = node.get(name)
    if value is None:
        return default
    return value.lower() not in {"0", "false", "no"}


def _format_number(value: float | int) -> str:
    if isinstance(value, int):
        return str(value)
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text if text and text != "-0" else "0"


def _ascii(value: str, label: str) -> bytes:
    try:
        return value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise NativeScmlError(f"{label} must use ASCII for DST animation binaries: {value!r}") from exc


def _write_string(buffer: io.BytesIO, value: str, label: str) -> None:
    encoded = _ascii(value, label)
    buffer.write(struct.pack("<I", len(encoded)))
    buffer.write(encoded)


def _zip_write(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    zf.writestr(info, data)


def _xml_bytes(root: ET.Element) -> bytes:
    ET.indent(root, space="    ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _load_source_images(scml_path: Path, root: ET.Element) -> dict[tuple[int, int], SourceImage]:
    images: dict[tuple[int, int], SourceImage] = {}
    image_names: dict[str, Path] = {}

    for folder_node in root.findall("folder"):
        folder_id = _int_attr(folder_node, "id", 0)
        symbol_name = folder_node.get("name", f"symbol_{folder_id}").lstrip("/")
        for file_node in folder_node.findall("file"):
            file_id = _int_attr(file_node, "id", 0)
            relative_name = file_node.get("name")
            if not relative_name:
                raise NativeScmlError(f"Folder {symbol_name!r} file {file_id} has no name.")
            source_path = (scml_path.parent / relative_name.replace("\\", "/")).resolve()
            if not source_path.is_file():
                raise FileNotFoundError(f"Missing SCML image: {source_path}")

            with Image.open(source_path) as opened:
                rgba = opened.convert("RGBA")
                width = _int_attr(file_node, "width", rgba.width)
                height = _int_attr(file_node, "height", rgba.height)
                if width <= 0 or height <= 0:
                    width, height = rgba.size
                if rgba.size != (width, height):
                    rgba = rgba.resize((width, height), Image.Resampling.LANCZOS)
                output = io.BytesIO()
                rgba.save(output, format="PNG")

            image_name = Path(relative_name).stem
            existing = image_names.get(image_name.lower())
            if existing is not None and existing != source_path:
                raise NativeScmlError(
                    "SCML image basenames must be unique because the official intermediate zip "
                    f"flattens them: {existing.name!r} and {source_path.name!r}"
                )
            image_names[image_name.lower()] = source_path
            images[(folder_id, file_id)] = SourceImage(
                folder_id=folder_id,
                file_id=file_id,
                symbol_name=symbol_name,
                source_path=source_path,
                image_name=image_name,
                width=width,
                height=height,
                pivot_x=_float_attr(file_node, "pivot_x", 0.0),
                pivot_y=_float_attr(file_node, "pivot_y", 1.0),
                png_bytes=output.getvalue(),
            )

    if not images:
        raise NativeScmlError(f"{scml_path} has no folder/file image entries.")
    return images


def _parse_mainline(animation_node: ET.Element) -> tuple[
    dict[tuple[int, int], MainlineRef], dict[int, MainlineRef], dict[tuple[int, int], MainlineRef]
]:
    object_refs: dict[tuple[int, int], MainlineRef] = {}
    first_object_refs: dict[int, MainlineRef] = {}
    bone_refs: dict[tuple[int, int], MainlineRef] = {}
    first_bone_refs: dict[int, MainlineRef] = {}
    mainline = animation_node.find("mainline")
    if mainline is None:
        return object_refs, first_object_refs, bone_refs

    for main_key in sorted(mainline.findall("key"), key=lambda node: _int_attr(node, "time", 0)):
        for ref_node in main_key.findall("object_ref"):
            timeline_id = _int_attr(ref_node, "timeline", 0)
            key_id = _int_attr(ref_node, "key", 0)
            ref = MainlineRef(
                timeline=timeline_id,
                key=key_id,
                z_index=_int_attr(ref_node, "z_index", 0),
                parent=_int_attr(ref_node, "parent", -1),
                ref_id=_int_attr(ref_node, "id", 0),
                abs_x=_float_attr(ref_node, "abs_x", 0.0),
                abs_y=_float_attr(ref_node, "abs_y", 0.0),
                abs_pivot_x=float(ref_node.get("abs_pivot_x")) if ref_node.get("abs_pivot_x") else None,
                abs_pivot_y=float(ref_node.get("abs_pivot_y")) if ref_node.get("abs_pivot_y") else None,
                abs_angle=_float_attr(ref_node, "abs_angle", 0.0),
                abs_scale_x=_float_attr(ref_node, "abs_scale_x", 1.0),
                abs_scale_y=_float_attr(ref_node, "abs_scale_y", 1.0),
                abs_a=_float_attr(ref_node, "abs_a", 1.0),
            )
            object_refs[(timeline_id, key_id)] = ref
            first_object_refs.setdefault(timeline_id, ref)

        for ref_node in main_key.findall("bone_ref"):
            timeline_id = _int_attr(ref_node, "timeline", 0)
            key_id = _int_attr(ref_node, "key", 0)
            ref = MainlineRef(
                timeline=timeline_id,
                key=key_id,
                parent=_int_attr(ref_node, "parent", -1),
                ref_id=_int_attr(ref_node, "id", 0),
            )
            bone_refs[(timeline_id, key_id)] = ref
            first_bone_refs.setdefault(timeline_id, ref)

    for timeline_id, ref in first_bone_refs.items():
        bone_refs.setdefault((timeline_id, -1), ref)
    return object_refs, first_object_refs, bone_refs


def _parse_timeline(
    timeline_node: ET.Element,
    images: dict[tuple[int, int], SourceImage],
    object_refs: dict[tuple[int, int], MainlineRef],
    first_object_refs: dict[int, MainlineRef],
    bone_refs: dict[tuple[int, int], MainlineRef],
) -> Timeline:
    timeline_id = _int_attr(timeline_node, "id", 0)
    object_type = timeline_node.get("object_type", "sprite")
    keys: list[TimelineKey] = []

    for key_node in sorted(timeline_node.findall("key"), key=lambda node: _int_attr(node, "time", 0)):
        key_id = _int_attr(key_node, "id", len(keys))
        spin = _int_attr(key_node, "spin", 1)
        child = key_node.find("bone" if object_type == "bone" else "object")
        if child is None:
            continue

        if object_type == "bone":
            ref = bone_refs.get((timeline_id, key_id)) or bone_refs.get((timeline_id, -1))
            pose = Pose(
                x=_float_attr(child, "x", 0.0),
                y=_float_attr(child, "y", 0.0),
                angle_degrees=_float_attr(child, "angle", 0.0),
                scale_x=_float_attr(child, "scale_x", 1.0),
                scale_y=_float_attr(child, "scale_y", 1.0),
                alpha=_float_attr(child, "a", 1.0),
                parent=ref.parent if ref else -1,
                ref_id=ref.ref_id if ref else timeline_id,
            )
        else:
            folder_id = _int_attr(child, "folder", 0)
            file_id = _int_attr(child, "file", 0)
            source = images.get((folder_id, file_id))
            if source is None:
                raise NativeScmlError(
                    f"Timeline {timeline_id} key {key_id} references missing folder/file "
                    f"{folder_id}/{file_id}."
                )
            ref = object_refs.get((timeline_id, key_id)) or first_object_refs.get(timeline_id)
            pose = Pose(
                x=_float_attr(child, "x", ref.abs_x if ref else 0.0),
                y=_float_attr(child, "y", ref.abs_y if ref else 0.0),
                pivot_x=_float_attr(
                    child,
                    "pivot_x",
                    ref.abs_pivot_x if ref and ref.abs_pivot_x is not None else source.pivot_x,
                ),
                pivot_y=_float_attr(
                    child,
                    "pivot_y",
                    ref.abs_pivot_y if ref and ref.abs_pivot_y is not None else source.pivot_y,
                ),
                angle_degrees=_float_attr(child, "angle", ref.abs_angle if ref else 0.0),
                scale_x=_float_attr(child, "scale_x", ref.abs_scale_x if ref else 1.0),
                scale_y=_float_attr(child, "scale_y", ref.abs_scale_y if ref else 1.0),
                alpha=_float_attr(child, "a", ref.abs_a if ref else 1.0),
                folder_id=folder_id,
                file_id=file_id,
                z_index=ref.z_index if ref else 0,
                parent=ref.parent if ref else -1,
                ref_id=ref.ref_id if ref else timeline_id,
            )

        keys.append(
            TimelineKey(
                key_id=key_id,
                time=_int_attr(key_node, "time", 0),
                spin=spin,
                pose=pose,
            )
        )

    return Timeline(
        timeline_id=timeline_id,
        name=timeline_node.get("name", f"timeline_{timeline_id}"),
        object_type=object_type,
        keys=tuple(keys),
    )


def _parse_animations(
    root: ET.Element,
    images: dict[tuple[int, int], SourceImage],
) -> list[AnimationSource]:
    animations: list[AnimationSource] = []
    for entity_node in root.findall("entity"):
        root_name = entity_node.get("name", "root")
        for animation_node in entity_node.findall("animation"):
            length = _int_attr(animation_node, "length", 0)
            object_refs, first_object_refs, bone_refs = _parse_mainline(animation_node)
            timelines = tuple(
                _parse_timeline(
                    timeline_node,
                    images,
                    object_refs,
                    first_object_refs,
                    bone_refs,
                )
                for timeline_node in sorted(
                    animation_node.findall("timeline"),
                    key=lambda node: _int_attr(node, "id", 0),
                )
            )
            if length <= 0 or not any(timeline.keys for timeline in timelines):
                continue
            animations.append(
                AnimationSource(
                    name=animation_node.get("name", "anim"),
                    root_name=root_name,
                    length=length,
                    looping=_bool_attr(animation_node, "looping", True),
                    timelines=timelines,
                    mainline_refs=object_refs,
                    first_refs=first_object_refs,
                )
            )
    return animations


def _lerp(start: float, end: float, blend: float) -> float:
    return start + (end - start) * blend


def _lerp_angle(start: float, end: float, blend: float, spin: int) -> float:
    if spin < 0 and end > start:
        end -= 360.0
    elif spin >= 0 and end < start:
        end += 360.0
    return math.radians(_lerp(start, end, blend))


def _sample_timeline(
    timeline: Timeline,
    time: int,
    length: int,
    looping: bool,
    images: dict[tuple[int, int], SourceImage],
) -> SampledPose | None:
    if not timeline.keys:
        return None
    start = timeline.keys[0]
    end = start
    for key in timeline.keys:
        if key.time == time:
            start = end = key
            break
        if key.time < time:
            start = end = key
        else:
            end = key
            break

    end_time = end.time
    wrapped = False
    if start is timeline.keys[-1] and looping and start.time != time:
        end = timeline.keys[0]
        end_time = length + end.time
        wrapped = True

    blend = 0.0 if end_time == start.time else (time - start.time) / float(end_time - start.time)
    a = start.pose
    b = end.pose
    pose = Pose(
        x=_lerp(a.x, b.x, blend),
        y=_lerp(a.y, b.y, blend),
        pivot_x=_lerp(a.pivot_x, b.pivot_x, blend),
        pivot_y=_lerp(a.pivot_y, b.pivot_y, blend),
        angle_degrees=a.angle_degrees,
        scale_x=_lerp(a.scale_x, b.scale_x, blend),
        scale_y=_lerp(a.scale_y, b.scale_y, blend),
        alpha=_lerp(a.alpha, b.alpha, blend),
        folder_id=a.folder_id,
        file_id=a.file_id,
        z_index=a.z_index,
        parent=a.parent,
        ref_id=a.ref_id,
    )
    return SampledPose(
        pose=pose,
        angle_radians=(
            math.radians(_lerp(a.angle_degrees, b.angle_degrees, blend))
            if wrapped
            else _lerp_angle(a.angle_degrees, b.angle_degrees, blend, start.spin)
        ),
        source=images.get((a.folder_id, a.file_id)) if timeline.object_type != "bone" else None,
    )


def _flatten_bones(sampled: list[SampledPose]) -> dict[int, BoneWorldPose]:
    local = {
        item.pose.ref_id: BoneWorldPose(
            ref_id=item.pose.ref_id,
            parent=item.pose.parent,
            x=item.pose.x,
            y=item.pose.y,
            scale_x=item.pose.scale_x,
            scale_y=item.pose.scale_y,
            angle=item.angle_radians,
        )
        for item in sampled
    }
    world: dict[int, BoneWorldPose] = {}
    active: set[int] = set()

    def resolve(ref_id: int) -> BoneWorldPose:
        if ref_id in world:
            return world[ref_id]
        if ref_id in active:
            raise NativeScmlError(f"Bone parent cycle detected at id {ref_id}.")
        active.add(ref_id)
        current = local[ref_id]
        if current.parent >= 0 and current.parent in local:
            parent = resolve(current.parent)
            sx = current.x * parent.scale_x
            sy = current.y * parent.scale_y
            sine = math.sin(parent.angle)
            cosine = math.cos(parent.angle)
            current = BoneWorldPose(
                ref_id=current.ref_id,
                parent=-1,
                x=parent.x + sx * cosine - sy * sine,
                y=parent.y + sx * sine + sy * cosine,
                scale_x=current.scale_x * parent.scale_x,
                scale_y=current.scale_y * parent.scale_y,
                angle=current.angle + parent.angle,
            )
        active.remove(ref_id)
        world[ref_id] = current
        return current

    for bone_id in local:
        resolve(bone_id)
    return world


def _apply_bone(item: SampledPose, bones: dict[int, BoneWorldPose]) -> SampledPose:
    bone = bones.get(item.pose.parent)
    if bone is None:
        return item
    pose = item.pose
    sx = pose.x * bone.scale_x
    sy = pose.y * bone.scale_y
    sine = math.sin(bone.angle)
    cosine = math.cos(bone.angle)
    return SampledPose(
        pose=Pose(
            x=bone.x + sx * cosine - sy * sine,
            y=bone.y + sx * sine + sy * cosine,
            pivot_x=pose.pivot_x,
            pivot_y=pose.pivot_y,
            angle_degrees=pose.angle_degrees,
            scale_x=pose.scale_x * bone.scale_x,
            scale_y=pose.scale_y * bone.scale_y,
            alpha=pose.alpha,
            folder_id=pose.folder_id,
            file_id=pose.file_id,
            z_index=pose.z_index,
            parent=-1,
            ref_id=pose.ref_id,
        ),
        angle_radians=item.angle_radians + bone.angle,
        source=item.source,
    )


def _matrix_for_pose(item: SampledPose) -> tuple[float, float, float, float, float, float]:
    source = item.source
    if source is None:
        raise NativeScmlError("Sprite pose has no source image.")
    pose = item.pose
    pivot_x = source.width / 2.0 - pose.pivot_x * source.width
    pivot_y = -(source.height / 2.0 - pose.pivot_y * source.height)
    cosine = math.cos(item.angle_radians)
    sine = math.sin(item.angle_radians)
    m00 = cosine * pose.scale_x
    m01 = sine * pose.scale_y
    m10 = -sine * pose.scale_x
    m11 = cosine * pose.scale_y
    tx = pose.x + m00 * pivot_x + m01 * pivot_y
    ty = -pose.y + m10 * pivot_x + m11 * pivot_y
    return m00, m10, m01, m11, tx, ty


def _build_xml(
    scml_path: Path,
    root: ET.Element,
    images: dict[tuple[int, int], SourceImage],
    animations: list[AnimationSource],
) -> bytes:
    build_animation = next((animation for animation in animations if animation.name.startswith("BUILD")), None)
    build_pivots: dict[tuple[int, int], tuple[float, float]] = {}
    if build_animation is not None:
        for timeline in build_animation.timelines:
            if timeline.object_type == "bone":
                continue
            for key in timeline.keys:
                if key.time == 0:
                    source = images[(key.pose.folder_id, key.pose.file_id)]
                    build_pivots[(source.folder_id, source.file_id)] = (
                        source.width / 2.0 - key.pose.pivot_x * source.width,
                        -(source.height / 2.0 - key.pose.pivot_y * source.height),
                    )
    build_root = ET.Element("Build", {"name": scml_path.stem})
    folders = sorted(root.findall("folder"), key=lambda node: _int_attr(node, "id", 0))
    for folder_node in folders:
        folder_id = _int_attr(folder_node, "id", 0)
        symbol = ET.SubElement(
            build_root,
            "Symbol",
            {"name": folder_node.get("name", f"symbol_{folder_id}").lstrip("/")},
        )
        for file_node in sorted(folder_node.findall("file"), key=lambda node: _int_attr(node, "id", 0)):
            source = images[(folder_id, _int_attr(file_node, "id", 0))]
            if build_animation is None:
                x = y = 0.0
                duration = 1
            else:
                x, y = build_pivots.get(
                    (source.folder_id, source.file_id),
                    (
                        source.width / 2.0 - source.pivot_x * source.width,
                        -(source.height / 2.0 - source.pivot_y * source.height),
                    ),
                )
                duration = 1 if build_animation.name == "BUILD_PLAYER" else 10
            ET.SubElement(
                symbol,
                "Frame",
                {
                    "framenum": str(source.file_id),
                    "duration": str(duration),
                    "image": source.image_name,
                    "w": str(source.width),
                    "h": str(source.height),
                    "x": _format_number(x),
                    "y": _format_number(y),
                },
            )
    return _xml_bytes(build_root)


def _animation_xml(
    animations: list[AnimationSource],
    images: dict[tuple[int, int], SourceImage],
) -> bytes:
    root = ET.Element("Anims")
    for animation in animations:
        sprite_timelines = tuple(
            timeline for timeline in animation.timelines if timeline.object_type != "bone" and timeline.keys
        )
        bone_timelines = tuple(
            timeline for timeline in animation.timelines if timeline.object_type == "bone" and timeline.keys
        )
        if not sprite_timelines:
            continue
        anim_node = ET.SubElement(
            root,
            "anim",
            {
                "name": animation.name,
                "root": animation.root_name,
                "numframes": str(len(range(0, animation.length, FRAME_MILLIS)) * FRAME_MILLIS),
                "framerate": str(FRAME_RATE),
            },
        )
        timeline_count = len(sprite_timelines)
        for frame_index, time in enumerate(range(0, animation.length, FRAME_MILLIS)):
            sampled_bones = [
                sampled
                for timeline in bone_timelines
                if (sampled := _sample_timeline(timeline, time, animation.length, animation.looping, images))
                is not None
            ]
            bone_world = _flatten_bones(sampled_bones)
            elements: list[tuple[Timeline, SampledPose]] = []
            frame_width = frame_height = 0
            for timeline in sprite_timelines:
                sampled = _sample_timeline(timeline, time, animation.length, animation.looping, images)
                if sampled is None or sampled.source is None or sampled.pose.alpha < 0.5:
                    continue
                sampled = _apply_bone(sampled, bone_world)
                frame_width = sampled.source.width
                frame_height = sampled.source.height
                elements.append((timeline, sampled))

            frame_node = ET.SubElement(
                anim_node,
                "frame",
                {
                    "idx": str(frame_index * FRAME_MILLIS),
                    "w": str(frame_width),
                    "h": str(frame_height),
                    "x": "0",
                    "y": "0",
                },
            )
            for timeline_index, (timeline, sampled) in enumerate(elements):
                source = sampled.source
                assert source is not None
                m_a, m_b, m_c, m_d, m_tx, m_ty = _matrix_for_pose(sampled)
                ET.SubElement(
                    frame_node,
                    "element",
                    {
                        "name": source.symbol_name,
                        "layername": f"timeline_{timeline.timeline_id}",
                        "frame": str(sampled.pose.file_id),
                        "z_index": str(timeline_count - sampled.pose.z_index),
                        "m_a": _format_number(m_a),
                        "m_b": _format_number(m_b),
                        "m_c": _format_number(m_c),
                        "m_d": _format_number(m_d),
                        "m_tx": _format_number(m_tx),
                        "m_ty": _format_number(m_ty),
                    },
                )
    return _xml_bytes(root)


def export_scml_intermediate(scml_path: Path, output_zip: Path | None = None) -> Path:
    source = scml_path.expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".scml":
        raise FileNotFoundError(f"SCML input not found: {source}")
    root = ET.parse(source).getroot()
    if root.tag != "spriter_data":
        raise NativeScmlError(f"{source} is not a Spriter SCML document.")
    images = _load_source_images(source, root)
    animations = _parse_animations(root, images)
    build_xml = _build_xml(source, root, images, animations)
    animation_xml = _animation_xml(animations, images)
    destination = (output_zip or source.with_suffix(".zip")).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w") as zf:
        _zip_write(zf, "build.xml", build_xml)
        _zip_write(zf, "animation.xml", animation_xml)
        for image in sorted(images.values(), key=lambda item: item.image_name.lower()):
            _zip_write(zf, f"{image.image_name}.png", image.png_bytes)
    return destination


def _strhash(value: str, hashes: dict[int, str]) -> int:
    _ascii(value, "hashed name")
    result = 0
    for character in value:
        code = ord(character.lower())
        result = (code + (result << 6) + (result << 16) - result) & 0xFFFFFFFF
    hashes[result] = value
    return result


def _read_intermediate(source: Path) -> tuple[bytes, bytes | None, dict[str, Image.Image]]:
    try:
        with zipfile.ZipFile(source) as zf:
            names = {name.lower(): name for name in zf.namelist()}
            build_name = names.get("build.xml")
            if build_name is None:
                raise NativeScmlError(f"{source} does not contain build.xml.")
            build_xml = zf.read(build_name)
            anim_name = names.get("animation.xml")
            animation_xml = zf.read(anim_name) if anim_name else None
            images: dict[str, Image.Image] = {}
            for name in zf.namelist():
                if name.lower().endswith(".png"):
                    with Image.open(io.BytesIO(zf.read(name))) as opened:
                        images[Path(name).stem.lower()] = opened.convert("RGBA")
    except zipfile.BadZipFile as exc:
        raise NativeScmlError(f"Invalid intermediate zip: {source}") from exc
    return build_xml, animation_xml, images


def _pack_atlases(
    images: dict[str, Image.Image],
    max_texture_size: int,
    square: bool,
    padding: int = 1,
) -> tuple[list[Image.Image], dict[str, AtlasLocation]]:
    if max_texture_size < 4 or max_texture_size & (max_texture_size - 1):
        raise NativeScmlError("max_texture_size must be a power of two and at least 4.")
    packed_images = [
        PackedImage(
            source=Path(f"{name}.png"),
            name=name,
            image=expand_with_border(bleed_transparent_pixels(image), padding),
        )
        for name, image in images.items()
    ]
    packed_images.sort(
        key=lambda item: (-(item.image.width * item.image.height), item.name.lower())
    )
    pages: list[AtlasPage] = []
    for packed in packed_images:
        width, height = packed.image.size
        if width > max_texture_size or height > max_texture_size:
            raise NativeScmlError(
                f"Image {packed.source.name} ({width}x{height} with padding) exceeds "
                f"the maximum atlas size {max_texture_size}."
            )
        selected_page: AtlasPage | None = None
        selected_box: AtlasBBox | None = None
        for page in pages:
            box = try_insert_image(width, height, page.boxes, max_texture_size)
            if box is not None:
                selected_page, selected_box = page, box
                break
        if selected_page is None:
            selected_page = AtlasPage()
            pages.append(selected_page)
            selected_box = try_insert_image(width, height, selected_page.boxes, max_texture_size)
        if selected_box is None:
            raise NativeScmlError(f"Could not place image {packed.source.name} in an atlas.")
        selected_page.boxes.append(selected_box)
        selected_page.placements.append(
            Placement(packed=packed, x=selected_box.x, y=selected_box.y)
        )

    locations: dict[str, AtlasLocation] = {}
    atlas_images: list[Image.Image] = []
    for atlas_index, page in enumerate(pages):
        max_x = max(item.x + item.packed.image.width for item in page.placements)
        max_y = max(item.y + item.packed.image.height for item in page.placements)
        atlas_width = max(4, next_power_of_two(max_x))
        atlas_height = max(4, next_power_of_two(max_y))
        if square:
            atlas_width = atlas_height = max(atlas_width, atlas_height)
        atlas_image = build_atlas_image(atlas_width, atlas_height, page.placements)
        atlas_images.append(atlas_image)
        for placement in page.placements:
            original = images[placement.packed.name.lower()]
            locations[placement.packed.name.lower()] = AtlasLocation(
                atlas_index=atlas_index,
                x=placement.x + padding,
                y=placement.y + padding,
                width=original.width,
                height=original.height,
                atlas_width=atlas_width,
                atlas_height=atlas_height,
            )
    return atlas_images, locations


def _build_binary(
    build_xml: bytes,
    images: dict[str, Image.Image],
    texture_format: str,
    max_texture_size: int,
    square: bool,
) -> tuple[bytes, list[bytes]]:
    root = ET.fromstring(build_xml)
    requested_names = {
        frame.get("image", "").lower()
        for frame in root.findall(".//Frame")
        if frame.get("image")
    }
    missing = sorted(name for name in requested_names if name not in images)
    if missing:
        raise NativeScmlError(f"Intermediate zip is missing PNG files: {', '.join(missing)}")
    selected_images = {name: images[name] for name in requested_names}
    atlas_images, locations = _pack_atlases(selected_images, max_texture_size, square)
    if texture_format == "bc3":
        atlas_payloads = [build_dxt5_ktex(image) for image in atlas_images]
    elif texture_format == "argb":
        atlas_payloads = [build_argb_ktex(image) for image in atlas_images]
    else:
        raise NativeScmlError(f"Native texture format must be bc3 or argb, got {texture_format!r}.")

    hashes: dict[int, str] = {}
    vertices: list[tuple[float, float, float, float, float, float]] = []
    symbols = list(root.findall("Symbol"))
    symbols.sort(key=lambda node: _strhash(node.get("name", ""), hashes))
    output = io.BytesIO()
    output.write(b"BILD")
    output.write(struct.pack("<I", BUILD_VERSION))
    output.write(struct.pack("<I", len(symbols)))
    output.write(struct.pack("<I", len(root.findall(".//Frame"))))
    _write_string(output, Path(root.get("name", "build")).stem, "build name")
    output.write(struct.pack("<I", len(atlas_payloads)))
    for index in range(len(atlas_payloads)):
        _write_string(output, f"atlas-{index}.tex", "atlas name")

    for symbol in symbols:
        symbol_name = symbol.get("name", "")
        output.write(struct.pack("<I", _strhash(symbol_name, hashes)))
        frames = symbol.findall("Frame")
        output.write(struct.pack("<I", len(frames)))
        for frame in frames:
            image_name = frame.get("image", "").lower()
            location = locations[image_name]
            width = float(frame.get("w", location.width))
            height = float(frame.get("h", location.height))
            x = float(frame.get("x", 0.0))
            y = float(frame.get("y", 0.0))
            alpha_index = len(vertices)
            left = x - width / 2.0
            right = left + width
            top = y - height / 2.0
            bottom = top + height
            u_min = location.x / float(location.atlas_width)
            u_max = (location.x + location.width) / float(location.atlas_width)
            v_min = 1.0 - location.y / float(location.atlas_height)
            v_max = 1.0 - (location.y + location.height) / float(location.atlas_height)
            sampler = float(location.atlas_index)
            vertices.extend(
                [
                    (left, top, 0.0, u_min, v_min, sampler),
                    (right, top, 0.0, u_max, v_min, sampler),
                    (left, bottom, 0.0, u_min, v_max, sampler),
                    (right, top, 0.0, u_max, v_min, sampler),
                    (right, bottom, 0.0, u_max, v_max, sampler),
                    (left, bottom, 0.0, u_min, v_max, sampler),
                ]
            )
            output.write(struct.pack("<II", _int_attr(frame, "framenum", 0), _int_attr(frame, "duration", 1)))
            output.write(struct.pack("<ffff", x, y, width, height))
            output.write(struct.pack("<II", alpha_index, 6))

    output.write(struct.pack("<I", len(vertices)))
    for vertex in vertices:
        output.write(struct.pack("<ffffff", *vertex))
    output.write(struct.pack("<I", len(hashes)))
    for hash_value, name in sorted(hashes.items()):
        output.write(struct.pack("<I", hash_value))
        _write_string(output, name, "hashed build name")
    return output.getvalue(), atlas_payloads


def _split_facing(name: str) -> tuple[str, int]:
    for suffix, facing in FACING_SUFFIXES:
        if name.endswith(suffix):
            return name[: -len(suffix)], facing
    return name, ALL_FACINGS


def _anim_binary(animation_xml: bytes) -> bytes:
    root = ET.fromstring(animation_xml)
    animations = root.findall("anim")
    hashes: dict[int, str] = {}
    output = io.BytesIO()
    output.write(b"ANIM")
    output.write(struct.pack("<I", ANIM_VERSION))
    output.write(struct.pack("<I", len(root.findall(".//element"))))
    output.write(struct.pack("<I", len(root.findall(".//frame"))))
    output.write(struct.pack("<I", len(root.findall(".//event"))))
    output.write(struct.pack("<I", len(animations)))

    for animation in animations:
        anim_name, facing = _split_facing(animation.get("name", "anim"))
        _write_string(output, anim_name, "animation name")
        output.write(struct.pack("<B", facing))
        output.write(struct.pack("<I", _strhash(animation.get("root", "root"), hashes)))
        frames = animation.findall("frame")
        output.write(struct.pack("<fI", float(animation.get("framerate", FRAME_RATE)), len(frames)))
        for frame in frames:
            output.write(
                struct.pack(
                    "<ffff",
                    _float_attr(frame, "x", 0.0),
                    _float_attr(frame, "y", 0.0),
                    _float_attr(frame, "w", 0.0),
                    _float_attr(frame, "h", 0.0),
                )
            )
            events = frame.findall("event")
            output.write(struct.pack("<I", len(events)))
            for event in events:
                output.write(struct.pack("<I", _strhash(event.get("name", ""), hashes)))
            elements = sorted(frame.findall("element"), key=lambda node: _int_attr(node, "z_index", 0))
            output.write(struct.pack("<I", len(elements)))
            for index, element in enumerate(elements):
                output.write(struct.pack("<I", _strhash(element.get("name", ""), hashes)))
                output.write(struct.pack("<I", _int_attr(element, "frame", 0)))
                layer_name = element.get("layername", "").replace("\\", "/").split("/")[-1]
                output.write(struct.pack("<I", _strhash(layer_name, hashes)))
                z = (index / float(len(elements))) * EXPORT_DEPTH - EXPORT_DEPTH * 0.5 if elements else 0.0
                output.write(
                    struct.pack(
                        "<fffffff",
                        _float_attr(element, "m_a", 1.0),
                        _float_attr(element, "m_b", 0.0),
                        _float_attr(element, "m_c", 0.0),
                        _float_attr(element, "m_d", 1.0),
                        _float_attr(element, "m_tx", 0.0),
                        _float_attr(element, "m_ty", 0.0),
                        z,
                    )
                )

    output.write(struct.pack("<I", len(hashes)))
    for hash_value, name in sorted(hashes.items()):
        output.write(struct.pack("<I", hash_value))
        _write_string(output, name, "hashed animation name")
    return output.getvalue()


def compile_intermediate(
    source_zip: Path,
    output_dir: Path,
    *,
    texture_format: str = "bc3",
    max_texture_size: int = 2048,
    square: bool = False,
) -> Path:
    source = source_zip.expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".zip":
        raise FileNotFoundError(f"Intermediate animation zip not found: {source}")
    build_xml, animation_xml, images = _read_intermediate(source)
    build_binary, atlases = _build_binary(
        build_xml,
        images,
        texture_format=texture_format,
        max_texture_size=max_texture_size,
        square=square,
    )
    destination = output_dir.expanduser().resolve() / "anim" / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w") as zf:
        if animation_xml is not None and ET.fromstring(animation_xml).find("anim") is not None:
            _zip_write(zf, "anim.bin", _anim_binary(animation_xml))
        _zip_write(zf, "build.bin", build_binary)
        for index, atlas in enumerate(atlases):
            _zip_write(zf, f"atlas-{index}.tex", atlas)
    return destination


def build_scml(
    source: Path,
    output_dir: Path,
    *,
    texture_format: str = "bc3",
    max_texture_size: int = 2048,
    square: bool = False,
) -> tuple[Path, Path]:
    intermediate = export_scml_intermediate(source)
    final_zip = compile_intermediate(
        intermediate,
        output_dir,
        texture_format=texture_format,
        max_texture_size=max_texture_size,
        square=square,
    )
    return intermediate, final_zip
