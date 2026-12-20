
import cv2
from pathlib import Path


def process_image(file_path: str):
    """
    Read an uploaded image and extract basic image information.
    This does NOT detect road hazards.
    """

    image = cv2.imread(file_path)

    if image is None:
        raise ValueError("Invalid or unsupported image file.")

    height, width = image.shape[:2]
    channels = image.shape[2] if len(image.shape) == 3 else 1

    return {
        "media_type": "image",
        "width": width,
        "height": height,
        "channels": channels,
        "processing_status": "processed"
    }


def process_video(file_path: str):
    """
    Read video metadata and sample frames using OpenCV.
    This does NOT detect road hazards.
    """

    video = cv2.VideoCapture(file_path)

    if not video.isOpened():
        raise ValueError("Unable to open video. Unsupported codec or corrupted file.")

    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        total_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

        duration = total_frames / fps if fps and fps > 0 else 0

        # Sample up to 5 frames across the video.
        sample_count = min(5, total_frames)
        sampled_frames = []

        if sample_count > 0:
            positions = [
                int(i * (total_frames - 1) / max(sample_count - 1, 1))
                for i in range(sample_count)
            ]

            for position in positions:
                video.set(cv2.CAP_PROP_POS_FRAMES, position)
                success, frame = video.read()

                if success and frame is not None:
                    sampled_frames.append({
                        "frame_number": position,
                        "width": int(frame.shape[1]),
                        "height": int(frame.shape[0])
                    })

        if total_frames <= 0 or width <= 0 or height <= 0:
            raise ValueError("Video contains no readable frames.")

        return {
            "media_type": "video",
            "width": width,
            "height": height,
            "fps": round(fps, 2) if fps else 0,
            "total_frames": total_frames,
            "duration_seconds": round(duration, 2),
            "sampled_frames": sampled_frames,
            "processing_status": "processed"
        }

    finally:
        video.release()


def process_media(file_path: str, media_type: str):
    path = Path(file_path)

    if not path.is_file():
        raise ValueError("Media file does not exist.")

    if media_type == "image":
        return process_image(str(path))

    if media_type == "video":
        return process_video(str(path))

    raise ValueError("Unsupported media type.")
