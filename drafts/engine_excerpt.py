import math
import logging
from dataclasses import dataclass
from typing import Literal
import cv2
import numpy as np

internal_logger = logging.getLogger(__name__)
_MatchResult = tuple[Literal[True], tuple[int, int], tuple[tuple[int, int], tuple[int, int]]]
class _IndexMiss:
    pass
_INDEX_MISS = _IndexMiss()
_PEAK_CANDIDATE_CAP = 4096
_REFINE_CAP = 64
_COARSE_SIDE = 24
_COARSE_SLACK = 0.1
_COARSE_FIDELITY = 0.8
_SCALE_STEP = 1.05
_EQUALIZE_TILE_PX = 192
_DEFAULT_SCALE_RANGE = (0.8, 1.25)

@dataclass(frozen=True)
class _Coarse:
    score: float
    scale: float
    res: np.ndarray
    template_shape: tuple[int, int]


@dataclass(frozen=True)
class _Hit:
    x: int
    y: int
    w: int
    h: int
    score: float


def _gray(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _equalize(gray: np.ndarray) -> np.ndarray:
    """CLAHE with tiles of a fixed pixel size, so a crop and its frame get the same local mapping."""
    h, w = gray.shape[:2]
    tiles = (max(1, round(w / _EQUALIZE_TILE_PX)), max(1, round(h / _EQUALIZE_TILE_PX)))
    return cv2.createCLAHE(clipLimit=1.5, tileGridSize=tiles).apply(gray)


def _resize(image: np.ndarray, factor: float) -> np.ndarray:
    if math.isclose(factor, 1.0):
        return image
    h, w = image.shape[:2]
    size = (max(1, round(w * factor)), max(1, round(h * factor)))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA if factor < 1 else cv2.INTER_CUBIC)


def _coarse_factor(template: np.ndarray) -> float:
    """Largest reduction after which the template, enlarged back, still correlates with itself."""
    h, w = template.shape[:2]
    factor = min(1.0, _COARSE_SIDE / min(h, w))
    while factor < 1.0:
        restored = cv2.resize(_resize(template, factor), (w, h), interpolation=cv2.INTER_LINEAR)
        if cv2.matchTemplate(template, restored, cv2.TM_CCOEFF_NORMED)[0, 0] >= _COARSE_FIDELITY:
            return factor
        factor = min(1.0, factor * 2)
    return 1.0


def _fits(template: np.ndarray, frame: np.ndarray) -> bool:
    return template.shape[0] <= frame.shape[0] and template.shape[1] <= frame.shape[1]


def _scale_grid(low: float, high: float) -> tuple[float, ...]:
    step = math.log(_SCALE_STEP)
    first, last = math.ceil(math.log(low) / step - 1e-9), math.floor(math.log(high) / step + 1e-9)
    return tuple(_SCALE_STEP ** k for k in range(first, last + 1)) or (math.sqrt(low * high),)


def _parse_scale_range(value) -> tuple[float, ...]:
    low, high = (float(v) for v in (value or _DEFAULT_SCALE_RANGE))
    if not 0 < low <= high:
        raise ValueError(f"scale_range must be [low, high] with 0 < low <= high, got {value!r}.")
    return _scale_grid(low, high)


def _coarse_scan(
    frame: np.ndarray, template: np.ndarray, factor: float, scales: tuple[float, ...]
) -> _Coarse | None:
    best: _Coarse | None = None
    for scale in scales:
        sized = _resize(template, scale * factor)
        if not _fits(sized, frame):
            continue
        res = cv2.matchTemplate(frame, sized, cv2.TM_CCOEFF_NORMED)
        score = float(res.max())
        if best is None or score > best.score:
            best = _Coarse(score, scale, res, sized.shape[:2])
    return best


def _refine(frame: np.ndarray, template: np.ndarray, center: tuple[float, float], margin: int) -> _Hit | None:
    """Best full-resolution placement of ``template`` within ``margin`` px of ``center``."""
    th, tw = template.shape[:2]
    x0 = max(0, round(center[0] - tw / 2) - margin)
    y0 = max(0, round(center[1] - th / 2) - margin)
    window = frame[y0 : y0 + th + 2 * margin, x0 : x0 + tw + 2 * margin]
    if not _fits(template, window):
        return None
    _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(window, template, cv2.TM_CCOEFF_NORMED))
    return _Hit(x0 + x, y0 + y, tw, th, float(score))


def _refine_scale(
    frame: np.ndarray, template: np.ndarray, scale: float, center: tuple[float, float], margin: int
) -> float:
    half_step = math.sqrt(_SCALE_STEP)
    trials = ((s, _refine(frame, _resize(template, s), center, margin)) for s in (scale / half_step, scale, scale * half_step))
    scored = [(hit.score, s) for s, hit in trials if hit is not None]
    return max(scored)[1] if scored else scale


def _pick(hits: list[_Hit], index: int | None) -> _Hit | _IndexMiss | None:
    """The strongest hit, or the ``index``-th in reading order."""
    if not hits:
        return None
    if index is None:
        return max(hits, key=lambda h: h.score)
    # hits[-1] would otherwise wrap silently to the last match.
    if index < 0 or index >= len(hits):
        return _INDEX_MISS
    return sorted(hits, key=lambda h: (h.y, h.x))[index]


class _PreparedTemplate:
    # Adapter: omit cache, calculate same derived arrays on demand.
    def __init__(self, bgr):
        self.bgr = bgr
    def get_gray(self):
        return _gray(self.bgr)
    def get_coarse_factor(self):
        return _coarse_factor(self.get_gray())
    def get_equalized(self):
        return _equalize(self.get_gray())
    def get_eq_coarse_factor(self):
        return _coarse_factor(self.get_equalized())

class EngineExcerpt:
    _scales = _parse_scale_range(None)
    def _match_template_fast(
        self, frame: np.ndarray, template: np.ndarray, confidence_level: float,
        index: int | None, prepared: _PreparedTemplate | None = None,
    ) -> _MatchResult | _IndexMiss | None:
        """Locate ``template`` in ``frame`` via normalised cross-correlation.

        Returns the match tuple on success, ``None`` when nothing clears
        ``confidence_level`` (caller may fall back to SIFT), or ``_INDEX_MISS``
        when distinct matches exist but ``index`` selects none. ``index=None``
        takes the strongest match; an integer takes the n-th distinct match in
        reading order. The first pass matches at the template's own size; only
        when it finds nothing does a second pass sweep ``scale_range``. That
        pass runs on contrast-equalised images, which keeps the many trial
        scales from lifting look-alike icons over the bar.
        """
        th, tw = template.shape[:2]
        if th == 0 or tw == 0:
            return None
        frame_gray = _gray(frame)
        prepared = prepared or _PreparedTemplate(bgr=template)
        found = self._search(
            frame_gray, prepared.get_gray(), confidence_level, index, (1.0,), prepared.get_coarse_factor()
        )
        if found is None:
            found = self._search(
                _equalize(frame_gray), prepared.get_equalized(), confidence_level, index, self._scales, prepared.get_eq_coarse_factor()
            )
        return found

    def _search(
        self, frame: np.ndarray, template: np.ndarray, confidence_level: float,
        index: int | None, scales: tuple[float, ...], factor: float | None = None,
    ) -> _MatchResult | _IndexMiss | None:
        """Pick the best scale on a coarse copy, then score each instance at full resolution."""
        if factor is None:
            factor = _coarse_factor(template)
        coarse = _coarse_scan(_resize(frame, factor), template, factor, scales)
        floor = confidence_level - _COARSE_SLACK
        if coarse is None or coarse.score < floor:
            return None
        ch, cw = coarse.template_shape
        peaks = self._distinct_peaks(coarse.res, floor, cw, ch)
        peaks.sort(key=lambda p: -coarse.res[p[1], p[0]])
        centers = [((x + cw / 2) / factor, (y + ch / 2) / factor) for x, y in peaks[:_REFINE_CAP]]
        margin = math.ceil(1 / factor) + 2
        scale = coarse.scale
        if len(scales) > 1:
            scale = _refine_scale(frame, template, scale, centers[0], margin)
        sized = _resize(template, scale)
        hits = [h for h in (_refine(frame, sized, c, margin) for c in centers) if h and h.score >= confidence_level]
        hit = _pick(hits, index)
        if not isinstance(hit, _Hit):
            return hit
        internal_logger.debug("Template matched at scale %.2f, score %.3f.", scale, hit.score)
        return True, (hit.x + hit.w // 2, hit.y + hit.h // 2), ((hit.x, hit.y), (hit.x + hit.w, hit.y + hit.h))

    @staticmethod
    def _distinct_peaks(
        res: np.ndarray, confidence_level: float, tw: int, th: int
    ) -> list[tuple[int, int]]:
        """Qualifying correlation peaks, one per matched instance, in reading order.

        ``matchTemplate`` correlates strongly across a neighbourhood of every
        true match, so the qualifying pixels are collapsed to one point per
        instance: a vectorised local-maximum filter first, then greedy
        suppression of anything within half a template of an already-kept peak.
        Suppression consults a boolean map and only the highest-scoring
        ``_PEAK_CANDIDATE_CAP`` local maxima enter the greedy pass, keeping the
        cost linear in candidates when degenerate frames correlate into huge
        plateaus of qualifying pixels. The radii are per-axis, so a
        wide-and-short template does not merge
        instances stacked vertically. Survivors are ordered top-to-bottom,
        left-to-right so ``index`` selects the n-th match *on screen*, the same
        way the OCR engines interpret it. Instances closer than half a
        template on an axis still merge, so ``index`` counts visual groups.
        """
        dx, dy = max(1, tw // 2), max(1, th // 2)
        neighbourhood = np.ones((2 * dy + 1, 2 * dx + 1), np.uint8)
        local_max = (res >= cv2.dilate(res, neighbourhood)) & (res >= confidence_level)
        ys, xs = np.nonzero(local_max)

        height, width = res.shape
        suppressed = np.zeros((height, width), dtype=bool)
        kept: list[tuple[int, int]] = []
        order = np.argsort(-res[ys, xs], kind="stable")[:_PEAK_CANDIDATE_CAP]
        for idx in order:
            x, y = int(xs[idx]), int(ys[idx])
            if suppressed[y, x]:
                continue
            kept.append((x, y))
            suppressed[
                max(0, y - dy + 1) : min(height, y + dy),
                max(0, x - dx + 1) : min(width, x + dx),
            ] = True
        return sorted(kept, key=lambda p: (p[1], p[0]))
