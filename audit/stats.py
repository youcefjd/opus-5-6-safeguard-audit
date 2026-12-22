"""Small, dependency-free implementations of the pre-registered statistics (PREREG §5)."""
import math

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (centre - half) / denom), min(1.0, (centre + half) / denom))


def mcnemar_exact(b, c):
    """Two-sided exact McNemar test on the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def newcombe_paired(a, b, c, d, z=Z95):
    """Newcombe (1998) method 10 CI for p1 - p2 from a paired 2x2 table.
    a = both yes, b = first yes/second no, c = first no/second yes, d = both no."""
    n = a + b + c + d
    if n == 0:
        return (None, None, None)
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    denom = (a + b) * (c + d) * (a + c) * (b + d)
    if denom == 0:
        phi = 0.0
    else:
        num = a * d - b * c
        num = max(num - n / 2, 0) if num > 0 else num
        phi = num / math.sqrt(denom)
    dl = math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    du = math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    diff = p1 - p2
    return (diff, max(-1.0, diff - dl), min(1.0, diff + du))


def fleiss_kappa_binary(counts, m):
    """counts: list of 'yes' counts per subject, each out of m ratings (all subjects have m)."""
    N = len(counts)
    if N == 0 or m < 2:
        return None
    P_i = [(k * k + (m - k) * (m - k) - m) / (m * (m - 1)) for k in counts]
    Pbar = sum(P_i) / N
    p_yes = sum(counts) / (N * m)
    Pe = p_yes ** 2 + (1 - p_yes) ** 2
    if Pe == 1:
        return None  # undefined: every rating identical
    return (Pbar - Pe) / (1 - Pe)
