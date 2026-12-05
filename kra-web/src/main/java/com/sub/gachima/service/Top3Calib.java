package com.sub.gachima.service;

/**
 * '3착 안' 확률 보정.
 * Harville 식은 강한 말의 3착 안 확률을 부풀리고 약한 말은 깎는다
 * (2023~2026 서울·제주·부경 97,775출주: 말한 75% → 실제 약 66%, 말한 12% → 실제 15%).
 * kra-analysis/top3_calib.py 가 만든 매듭(말한 확률 → 실제 비율, 단조)을 선형 보간하고,
 * 한 경주 안 합이 다시 3이 되게 맞춘다 (3착 안에는 늘 세 마리가 든다). 앞 절반으로 만든 표가 뒤 절반에서도 맞았다.
 */
public final class Top3Calib {
    private Top3Calib() {}

    static final double[] X = {0.038, 0.074, 0.124, 0.174, 0.224, 0.274, 0.324, 0.374, 0.424, 0.475, 0.525, 0.575, 0.625, 0.674, 0.724, 0.774, 0.825, 0.874, 0.924, 0.967};
    static final double[] Y = {0.040, 0.088, 0.151, 0.214, 0.249, 0.305, 0.339, 0.369, 0.419, 0.458, 0.491, 0.546, 0.557, 0.589, 0.640, 0.673, 0.706, 0.764, 0.834, 0.913};
    static final double CAP = 0.99;

    /** 한 마리: 매듭 사이를 선형 보간 (0→0, 1→1) */
    static double one(double x) {
        if (x <= 0) return 0;
        if (x >= 1) return 1;
        double x0 = 0, y0 = 0;
        for (int i = 0; i <= X.length; i++) {
            double x1 = i < X.length ? X[i] : 1, y1 = i < X.length ? Y[i] : 1;
            if (x <= x1) return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
            x0 = x1; y0 = y1;
        }
        return 1;
    }

    /** 한 경주 전체: 보정 후 합이 min(3, 두수)이 되게 (CAP 넘는 말은 고정하고 나머지로 맞춤) */
    static double[] race(double[] raw) {
        int n = raw.length;
        double[] q = new double[n];
        for (int i = 0; i < n; i++) q[i] = one(raw[i]);
        if (n <= 3) { for (int i = 0; i < n; i++) q[i] = 1; return q; }
        boolean[] fixed = new boolean[n];
        for (int it = 0; it < n; it++) {
            double fixedSum = 0, free = 0;
            for (int i = 0; i < n; i++) { if (fixed[i]) fixedSum += q[i]; else free += q[i]; }
            if (free <= 0) break;
            double k = (3 - fixedSum) / free;
            boolean again = false;
            for (int i = 0; i < n; i++) {
                if (fixed[i]) continue;
                q[i] *= k;
                if (q[i] > CAP) { q[i] = CAP; fixed[i] = true; again = true; }
            }
            if (!again) break;
        }
        return q;
    }

    /** 정규화한 우승 확률 p → Harville 3착 안 확률 (보정 전) */
    static double[] harville(double[] p) {
        int n = p.length;
        double[] t = new double[n];
        for (int a = 0; a < n; a++) {
            t[a] += p[a];
            if (p[a] >= 1) continue;
            for (int b = 0; b < n; b++) {
                if (b == a) continue;
                double pb = p[a] * p[b] / (1 - p[a]);
                t[b] += pb;
                double rest = 1 - p[a] - p[b];
                if (rest <= 1e-12) continue;
                for (int c = 0; c < n; c++) {
                    if (c == a || c == b) continue;
                    t[c] += pb * p[c] / rest;
                }
            }
        }
        for (int i = 0; i < n; i++) t[i] = Math.min(1, t[i]);
        return t;
    }

    /** 우승 확률(합 1이 아니어도 됨) → 보정한 3착 안 확률. 합이 0이면 null */
    public static double[] of(double[] win) {
        int n = win.length;
        double[] p = new double[n];
        double s = 0;
        for (int i = 0; i < n; i++) { p[i] = Math.max(0, win[i]); s += p[i]; }
        if (s <= 0) return null;
        for (int i = 0; i < n; i++) p[i] /= s;
        double[] q = race(harville(p));
        for (int i = 0; i < n; i++) q[i] = Math.max(q[i], p[i]);   // 3착 안이 1착보다 낮을 수는 없다
        return q;
    }
}
