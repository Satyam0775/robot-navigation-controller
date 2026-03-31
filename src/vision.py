import cv2
import numpy as np
from dataclasses import dataclass
from typing import Optional

from utils import decode_base64_image, bytes_to_numpy, get_logger
from config import HSV_GREEN_LOWER, HSV_GREEN_UPPER

log = get_logger("vision")

BLOCK_THRESHOLD       = 0.26
BLOCK_THRESHOLD_CLOSE = 0.18

ROI_FAR_TOP   = 0.65
ROI_NEAR_TOP  = 0.78

LEFT_END    = 0.30
RIGHT_START = 0.70


@dataclass
class SceneAnalysis:
    left_blocked:       bool
    center_blocked:     bool
    right_blocked:      bool
    left_ratio:         float
    center_ratio:       float
    right_ratio:        float
    close_center_ratio: float = 0.0
    close_left_ratio:   float = 0.0
    close_right_ratio:  float = 0.0

    def all_blocked(self) -> bool:
        return self.left_blocked and self.center_blocked and self.right_blocked

    def any_blocked(self) -> bool:
        return self.left_blocked or self.center_blocked or self.right_blocked


def _green_ratio(region: np.ndarray) -> float:
    total = region.size
    if total == 0:
        return 0.0
    return float(np.count_nonzero(region)) / total


def analyse_frame(b64_image: str) -> Optional[SceneAnalysis]:
    raw = decode_base64_image(b64_image)
    if raw is None:
        return None

    np_arr = bytes_to_numpy(raw)
    if np_arr is None:
        return None

    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None:
        return None

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    lower = np.array(HSV_GREEN_LOWER, dtype=np.uint8)
    upper = np.array(HSV_GREEN_UPPER, dtype=np.uint8)
    mask  = cv2.inRange(hsv, lower, upper)

    kernel = np.ones((4, 4), np.uint8)
    mask   = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel)
    mask   = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    h, w = mask.shape

    far_roi   = mask[int(h * ROI_FAR_TOP):,  :]
    close_roi = mask[int(h * ROI_NEAR_TOP):, :]

    l_end   = int(w * LEFT_END)
    r_start = int(w * RIGHT_START)

    lr  = _green_ratio(far_roi[:,   :l_end])
    cr  = _green_ratio(far_roi[:,   l_end:r_start])
    rr  = _green_ratio(far_roi[:,   r_start:])

    clr = _green_ratio(close_roi[:, :l_end])
    ccr = _green_ratio(close_roi[:, l_end:r_start])
    crr = _green_ratio(close_roi[:, r_start:])

    left_blocked   = lr > BLOCK_THRESHOLD
    center_blocked = (cr > BLOCK_THRESHOLD) or (ccr > BLOCK_THRESHOLD_CLOSE)
    right_blocked  = rr > BLOCK_THRESHOLD

    log.info(
        "Vision → L=%.2f C=%.2f R=%.2f | closeC=%.2f | blocked L=%s C=%s R=%s",
        lr, cr, rr, ccr, left_blocked, center_blocked, right_blocked,
    )

    return SceneAnalysis(
        left_blocked        = left_blocked,
        center_blocked      = center_blocked,
        right_blocked       = right_blocked,
        left_ratio          = lr,
        center_ratio        = cr,
        right_ratio         = rr,
        close_center_ratio  = ccr,
        close_left_ratio    = clr,
        close_right_ratio   = crr,
    )