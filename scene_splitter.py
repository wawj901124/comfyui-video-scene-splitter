import os
import cv2
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from datetime import datetime

try:
    import folder_paths
except ImportError:
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
    import folder_paths

class VideoSceneSplitter:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "视频路径": ("STRING", {"default": ""}),
                "目标帧率": ("INT", {"default": 16, "min": 1, "max": 60}),
                "相似度阈值": ("FLOAT", {"default": 0.9, "min": 0, "max": 1, "step": 0.01}),
                "抽帧间隔": ("INT", {"default": 1, "min": 1, "max": 30}),
                "输出基础目录": ("STRING", {"default": os.path.join(folder_paths.output_directory, "scene_split")}),
                "场景目录位数": ("INT", {"default": 4, "min": 1, "max": 10}),
            },
            "optional": {
                "缩放宽度": ("INT", {"default": 640, "min": 160, "max": 1920}),
                "缩放高度": ("INT", {"default": 360, "min": 90, "max": 1080}),
                "保存原始尺寸": ("BOOLEAN", {"default": True}),
            }
        }

    # 输出：目录、场景数、原帧率、实际帧率
    RETURN_TYPES = ("STRING", "INT", "INT", "INT")
    RETURN_NAMES = ("最终输出目录", "识别场景数量", "原视频帧率", "实际输出帧率")
    FUNCTION = "split_scenes"
    CATEGORY = "视频处理/场景拆分"

    def calculate_frame_similarity(self, frame1, frame2, width, height):
        frame1_resized = cv2.resize(frame1, (width, height))
        frame2_resized = cv2.resize(frame2, (width, height))
        gray1 = cv2.cvtColor(frame1_resized, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2_resized, cv2.COLOR_BGR2GRAY)
        ssim_value = ssim(gray1, gray2)
        return max(0.0, min(1.0, ssim_value))

    def save_frame(self, frame, save_path, save_original_size, resize_w, resize_h):
        if save_original_size:
            cv2.imwrite(save_path, frame)
        else:
            resized = cv2.resize(frame, (resize_w, resize_h))
            cv2.imwrite(save_path, resized)

    def resample_video_frames(self, video_path, target_fps):
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError("无法打开视频")

        original_fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        step = max(1, round(original_fps / target_fps)) if original_fps > 0 else 1
        frames = []
        idx = 0
        while True:
            ret, f = cap.read()
            if not ret:
                break
            if idx % step == 0:
                frames.append(f.copy())
            idx += 1
        cap.release()

        actual_fps = min(target_fps, original_fps) if original_fps > 0 else target_fps
        return frames, original_fps, actual_fps, (w, h)

    def split_scenes(
        self, 视频路径, 目标帧率, 相似度阈值, 抽帧间隔,
        输出基础目录, 场景目录位数,
        缩放宽度=640, 缩放高度=360, 保存原始尺寸=True
    ):
        if not os.path.exists(视频路径):
            raise FileNotFoundError("视频不存在")

        # 时间目录
        base = os.path.abspath(输出基础目录)
        time_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join(base, time_str)
        os.makedirs(out_dir, exist_ok=True)

        # 重采样（这里拿到原帧率）
        frames, original_fps, actual_fps, (w, h) = self.resample_video_frames(视频路径, 目标帧率)

        # 场景初始化
        scene_idx = 0
        fmt = f"scene_{{:0{场景目录位数}d}}"
        current_scene_dir = os.path.join(out_dir, fmt.format(scene_idx))
        os.makedirs(current_scene_dir, exist_ok=True)

        prev = None
        save_idx = 0
        proc = 0

        for frame in frames:
            if proc % 抽帧间隔 == 0:
                if prev is None:
                    fname = f"frame_{save_idx:06d}.png"
                    self.save_frame(frame, os.path.join(current_scene_dir, fname), 保存原始尺寸, 缩放宽度, 缩放高度)
                    prev = frame.copy()
                    save_idx += 1
                else:
                    sim = self.calculate_frame_similarity(prev, frame, 缩放宽度, 缩放高度)
                    if sim < 相似度阈值:
                        scene_idx += 1
                        current_scene_dir = os.path.join(out_dir, fmt.format(scene_idx))
                        os.makedirs(current_scene_dir, exist_ok=True)
                        save_idx = 0
                    fname = f"frame_{save_idx:06d}.png"
                    self.save_frame(frame, os.path.join(current_scene_dir, fname), 保存原始尺寸, 缩放宽度, 缩放高度)
                    prev = frame.copy()
                    save_idx += 1
            proc += 1

        total_scenes = scene_idx + 1
        
        # 关键：返回 原帧率(取整)
        return (out_dir, total_scenes, int(original_fps), int(actual_fps))