package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** '3착 안' 보정: 강한 말은 내리고 약한 말은 올리며, 경주 합은 3 */
class Top3CalibTest {

    @Test
    void oneFollowsTable() {
        assertEquals(0, Top3Calib.one(0), 1e-12);
        assertEquals(1, Top3Calib.one(1), 1e-12);
        assertEquals(0.673, Top3Calib.one(0.774), 1e-9);              // 매듭 그대로
        assertTrue(Top3Calib.one(0.76) < 0.68 && Top3Calib.one(0.76) > 0.65);   // 76% → 약 66%
        assertTrue(Top3Calib.one(0.12) > 0.14);                       // 약한 말은 조금 올라감
        double prev = 0;
        for (int i = 1; i <= 100; i++) { double y = Top3Calib.one(i / 100.0); assertTrue(y >= prev); prev = y; }
    }

    @Test
    void raceSumsToThreeAndShrinksFavourite() {
        double[] win = {0.55, 0.15, 0.08, 0.06, 0.05, 0.04, 0.03, 0.02, 0.01, 0.01};
        double[] raw = Top3Calib.harville(normalize(win));
        double[] q = Top3Calib.of(win);
        double s = 0;
        for (double x : q) s += x;
        assertEquals(3.0, s, 1e-6);
        assertTrue(q[0] < raw[0] - 0.03, "1위 말은 내려가야 한다: " + raw[0] + " → " + q[0]);
        assertTrue(q[9] > raw[9], "약한 말은 올라가야 한다");
        for (int i = 0; i < q.length; i++) assertTrue(q[i] >= win[i] - 1e-9);
        for (int i = 1; i < q.length; i++) assertTrue(q[i - 1] >= q[i] - 1e-9);   // 순서 유지
    }

    @Test
    void smallFieldAllIn() {
        double[] q = Top3Calib.of(new double[]{0.5, 0.3, 0.2});
        for (double x : q) assertEquals(1, x, 1e-12);
        assertNull(Top3Calib.of(new double[]{0, 0, 0, 0}));
    }

    private static double[] normalize(double[] w) {
        double s = 0;
        for (double x : w) s += x;
        double[] p = new double[w.length];
        for (int i = 0; i < w.length; i++) p[i] = w[i] / s;
        return p;
    }
}
