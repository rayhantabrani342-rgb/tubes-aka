"""0/1 Knapsack: memilih pengiriman dengan total prioritas maksimum.
weights = Delivery_Time (menit, int), values = skor prioritas, W = waktu kerja kurir.
"""
import sys


def knapsack_iteratif(weights, values, W):
    """Bottom-up DP. Waktu Theta(n*W), memori Theta(n*W)."""
    n = len(weights)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = weights[i - 1], values[i - 1]
        for c in range(W + 1):
            dp[i][c] = dp[i - 1][c]                      # tidak diambil
            if w <= c and dp[i - 1][c - w] + v > dp[i][c]:
                dp[i][c] = dp[i - 1][c - w] + v          # diambil
    chosen, c = [], W
    for i in range(n, 0, -1):                            # telusur balik
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(i - 1)
            c -= weights[i - 1]
    return dp[n][W], chosen[::-1]


def knapsack_rekursif(weights, values, W):
    """Top-down DP (memoization). Waktu dan memori O(n*W)."""
    n = len(weights)
    sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))
    memo = {}

    def solve(i, c):              # nilai terbaik dari i item pertama, sisa waktu c
        if i == 0:
            return 0
        if (i, c) in memo:
            return memo[(i, c)]
        best = solve(i - 1, c)
        w = weights[i - 1]
        if w <= c:
            best = max(best, solve(i - 1, c - w) + values[i - 1])
        memo[(i, c)] = best
        return best

    total = solve(n, W)
    chosen, c = [], W
    for i in range(n, 0, -1):
        if solve(i, c) != solve(i - 1, c):
            chosen.append(i - 1)
            c -= weights[i - 1]
    return total, chosen[::-1]


def knapsack_rekursif_murni(weights, values, W):
    """Tanpa memo (pembanding, n kecil saja). Terburuk Theta(2^n). Hanya nilai."""
    def solve(i, c):
        if i == 0:
            return 0
        best = solve(i - 1, c)
        if weights[i - 1] <= c:
            best = max(best, solve(i - 1, c - weights[i - 1]) + values[i - 1])
        return best
    return solve(len(weights), W)