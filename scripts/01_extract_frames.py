"""
文件：scripts/01_extract_frames.py
用途：从视频按 0.3 秒间隔导出 JPG 切片
你怎么用：
  python scripts/01_extract_frames.py
  python scripts/01_extract_frames.py "D:\路径\视频.mp4"
输出：视频同目录下新建文件夹，如 3014_xxx_20260616/
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

# 【作用】保证从项目根目录运行 python scripts/xx.py 时能找到 _common
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2  # type: ignore[reportMissingImports]

from _common import ROOT

# 【参数】切片间隔（秒），与科研设定一致
INTERVAL_SEC = 0.3
JPG_QUALITY = 95

# 【默认视频】不传参数时使用；请改成你的视频路径
DEFAULT_VIDEO = ROOT / "视频转url" / "3014_MC_C1_20211004_v1.MP4"


def resolve_video_path() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).expanduser()
    return DEFAULT_VIDEO


def build_target_frames(fps: float, frame_count: int, interval_sec: float):
    """【作用】计算要导出的帧号与时间戳列表"""
    target_frames, time_points = [], []
    t = 0.0
    while True:
        frame_no = int(round(t * fps))
        if frame_no >= frame_count:
            break
        if not target_frames or frame_no != target_frames[-1]:
            target_frames.append(frame_no)
            time_points.append(t)
        t += interval_sec
    return target_frames, time_points


def save_jpg(output_path: Path, frame, quality: int) -> bool:
    """【作用】保存 JPG；兼容 Windows 中文路径"""
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return False
    output_path.unlink(missing_ok=True)
    buffer.tofile(str(output_path))
    return output_path.exists()


def export_frames(video_path: Path) -> Path:
    """【输入】视频路径  【输出】切片文件夹路径"""
    if not video_path.exists():
        raise FileNotFoundError(f"未找到视频: {video_path}")

    output_dir = video_path.parent / f"{video_path.stem}_{datetime.now():%Y%m%d}"
    output_dir.mkdir(exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        targets, times = build_target_frames(fps, frame_count, INTERVAL_SEC)

        print(f"视频: {video_path.name}")
        print(f"导出: {len(targets)} 张 → {output_dir}")

        saved = 0
        for index, (frame_no, time_sec) in enumerate(zip(targets, times), start=1):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
            ok, frame = cap.read()
            if not ok:
                continue
            name = f"{index:06d}_{time_sec:.3f}s.jpg"
            if save_jpg(output_dir / name, frame, JPG_QUALITY):
                saved += 1
            if index % 100 == 0:
                print(f"  进度 {index}/{len(targets)}")

        print(f"完成: 成功 {saved} 张")
        return output_dir
    finally:
        cap.release()


def main() -> None:
    try:
        export_frames(resolve_video_path())
    except Exception as exc:
        print(f"失败: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
