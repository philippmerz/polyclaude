"""Side checks that need extra API calls (run after features/backtest).

fresh_join_dates  For 'fresh' wallets flagged by the informed-flow rule, ask /v2/user-stats
                  for join_date and lifetime trade count: are they really new accounts, or
                  just new to our market sample?
leaderboard       Current public month board (PNL): how many are in our scored set, and how
                  did their formation-period stats look (what a naive copier would pick)?
"""
from __future__ import annotations
import sys, json, os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from common import DAPI, DATA, get_json, RateLimiter

lim = RateLimiter(20)


def user_stats(w):
    try:
        return w, (get_json(f'{DAPI}/user-stats', {'user': w}, lim) or {}).get('data')
    except Exception as e:
        return w, {'error': str(e)[:80]}


def fresh_join_dates(wallets, n=300, seed=0):
    wallets = list(wallets)
    rng = np.random.default_rng(seed)
    if len(wallets) > n: wallets = list(rng.choice(wallets, n, replace=False))
    with ThreadPoolExecutor(8) as ex:
        return dict(ex.map(user_stats, wallets))


def leaderboard(period='month', n=200):
    rows, cur = [], None
    while len(rows) < n:
        p = {'cursor': cur} if cur else {'time_period': period, 'limit': 100}
        j = get_json(f'{DAPI}/leaderboard', p, lim)
        rows += j.get('data') or []
        cur = (j.get('pagination') or {}).get('next_cursor')
        if not cur: break
    return rows[:n]
