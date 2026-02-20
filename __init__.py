from .scene_splitter import VideoSceneSplitter

NODE_CLASS_MAPPINGS = {
    "VideoSceneSplitter": VideoSceneSplitter
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VideoSceneSplitter": "视频场景拆分器（完整版·含原帧率）"
}

__version__ = "1.4.0"
__author__ = "豆包"
__description__ = "指定帧率 + 时间目录 + 场景位数 + 输出原帧率"
__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]