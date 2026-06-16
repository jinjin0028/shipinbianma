from pathlib import Path
from datetime import datetime
import sys

import cv2  # type: ignore[reportMissingImports]


# 双击运行时默认处理这个视频；终端运行可传入其他视频路径覆盖它
DEFAULT_VIDEO_PATH = Path(
    r"d:\004视频中儿童行为研究\视频识别v3\视频转url\3017_MC_C1_20211024_v1.MP4"
)
INTERVAL_SEC = 0.3
JPG_QUALITY = 95


def resolve_video_path() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).expanduser()
    return DEFAULT_VIDEO_PATH


def build_target_frames(fps: float, frame_count: int, interval_sec: float):
    target_frames = []
    time_points = []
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


def save_jpg_unicode(output_path: Path, frame, jpg_quality: int) -> bool:
    # Windows 中文路径下，imwrite 可能失败；编码后写入更稳
    ok_encode, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, jpg_quality])
    if not ok_encode:
        return False
    output_path.unlink(missing_ok=True)
    buffer.tofile(str(output_path))
    return output_path.exists()


def export_frames(video_path: Path, interval_sec: float = INTERVAL_SEC) -> Path:
    if not video_path.exists():
        raise FileNotFoundError(f"未找到视频文件: {video_path}")

    process_date = datetime.now().strftime("%Y%m%d")
    output_dir = video_path.parent / f"{video_path.stem}_{process_date}"
    output_dir.mkdir(exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if fps <= 0 or frame_count <= 0:
            raise ValueError("无法正确读取视频帧率或总帧数")

        target_frames, time_points = build_target_frames(fps, frame_count, interval_sec)
        total_count = len(target_frames)

        print(f"视频: {video_path}")
        print(f"帧率: {fps:.3f}")
        print(f"总帧数: {frame_count}")
        print(f"切片间隔: {interval_sec} 秒")
        print(f"准备导出: {total_count} 张图片")
        print(f"输出文件夹: {output_dir}")

        saved_count = 0
        failed_count = 0

        for index, (target_frame, time_sec) in enumerate(zip(target_frames, time_points), start=1):
            cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
            ok, frame = cap.read()
            if not ok:
                failed_count += 1
                continue

            img_name = f"{index:06d}_{time_sec:.3f}s.jpg"
            output_path = output_dir / img_name
            if save_jpg_unicode(output_path, frame, JPG_QUALITY):
                saved_count += 1
            else:
                failed_count += 1

            if index % 100 == 0 or index == total_count:
                print(f"已处理 {index}/{total_count}，已保存 {saved_count} 张")

        print(f"处理完成：成功 {saved_count} 张，失败 {failed_count} 张")
        print(f"输出文件夹: {output_dir}")
        return output_dir
    finally:
        cap.release()


def main():
    video_path = resolve_video_path()
    try:
        export_frames(video_path)
    except Exception as exc:
        print(f"处理失败: {exc}")
    finally:
        # 双击运行时防止窗口直接关闭
        try:
            input("按回车键退出...")
        except EOFError:
            pass


if __name__ == "__main__":
    main()
