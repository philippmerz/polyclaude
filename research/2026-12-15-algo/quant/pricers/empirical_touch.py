
"""Empirical ("historical-path") touch pricer.

Gaussian reflection prices a barrier hit from variance alone. Real crypto paths are leptokurtic and mean-revert intraday,
so at equal variance moderate excursions are rarer than the Gaussian says. This pricer replaces the reflection formula
with the empirical distribution of the vol-normalised running extreme:
    X_up(s,H) = max_{u in (s, s+H]} ln(S_u/S_s) / (sigma_s sqrt(H)),   sigma_s = trailing realised vol at s
    P(touch K | S_t, sigma_t, H) = #{ s in history, s+H <= t : X(s,H) >= ln(K/S_t)/(sigma_t sqrt(H)) } / #history
Only windows that COMPLETED before t are used -> no look-ahead."""
from __future__ import annotations
import numpy as np

HOURS = np.array([3, 6, 12, 24, 48, 72, 120, 168, 240, 336, 504, 744])

class EmpiricalTouch:
    def __init__(self, t: np.ndarray, close: np.ndarray, step_h: int = 3, vol_lookback_h: int = 720):
        # hourly grid from minute data
        h0 = t[0] - t[0] % 3600
        grid = np.arange(h0, t[-1], 3600)
        idx = np.searchsorted(t, grid, side="right") - 1
        lp = np.log(close[np.maximum(idx, 0)])
        # hourly extremes of the minute series (resolution uses 1m candles, an hourly close would miss wicks)
        hour_of = np.searchsorted(grid, t, side="right") - 1
        lc = np.log(close)
        hi = np.full(len(grid), -np.inf); lo = np.full(len(grid), np.inf)
        np.maximum.at(hi, hour_of[hour_of >= 0], lc[hour_of >= 0]); np.minimum.at(lo, hour_of[hour_of >= 0], lc[hour_of >= 0])
        hi = np.where(np.isfinite(hi), hi, lp); lo = np.where(np.isfinite(lo), lo, lp)
        r = np.diff(lp, prepend=lp[0])
        rv = np.sqrt(np.convolve(r * r, np.ones(vol_lookback_h), "full")[: len(r)] / vol_lookback_h)  # per-hour sigma, trailing
        self.grid, self.lp = grid, lp
        starts = np.arange(vol_lookback_h, len(grid) - 1, step_h)
        Hmax = HOURS.max()
        up = np.full((len(starts), len(HOURS)), np.nan)
        dn = np.full((len(starts), len(HOURS)), np.nan)
        for i, s in enumerate(starts):
            segu = hi[s + 1 : s + 1 + Hmax] - lp[s]; segd = lo[s + 1 : s + 1 + Hmax] - lp[s]
            if len(segu) == 0:
                continue
            seg = segu
            cmax = np.maximum.accumulate(segu); cmin = np.minimum.accumulate(segd)
            for j, H in enumerate(HOURS):
                if H <= len(seg):
                    sd = rv[s] * np.sqrt(H)
                    up[i, j] = cmax[H - 1] / sd
                    dn[i, j] = -cmin[H - 1] / sd
        self.st, self.up, self.dn, self.rv = grid[starts], up, dn, rv

    def sigma_h(self, t: float) -> float:
        i = np.searchsorted(self.grid, t, side="right") - 1
        return float(self.rv[i])

    def prob(self, t: float, S: float, K: float, H_hours: float, lookback_days: float = 365) -> float:
        j = int(np.argmin(np.abs(np.log(HOURS / max(H_hours, 1.0)))))
        H = HOURS[j]
        ok = (self.st + H * 3600 <= t) & (self.st >= t - lookback_days * 86400)
        sd = self.sigma_h(t) * np.sqrt(max(H_hours, 1.0))
        x = abs(np.log(K / S)) / sd
        col = (self.up if K > S else self.dn)[ok, j]
        col = col[~np.isnan(col)]
        if len(col) < 50:
            return float("nan")
        return float((col >= x).mean())
