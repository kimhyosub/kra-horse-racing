package com.sub.gachima.service;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** 할인 Harville: 확률 합 1, 강한 말의 2·3착은 Harville 보다 낮게 */
class BetPicksOrderTest {

    @Test
    void sumsToOneAndDiscountsFavourite() {
        double[] p = {0.45, 0.2, 0.12, 0.08, 0.06, 0.04, 0.03, 0.02};
        int n = p.length;
        double[][] o2 = new double[n][n];
        double[][][] o3 = new double[n][n][n];
        BetPicks.orderProbs(p, o2, o3);
        double s2 = 0, s3 = 0;
        for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { s2 += o2[i][j]; for (int k = 0; k < n; k++) s3 += o3[i][j][k]; }
        assertEquals(1.0, s2, 1e-9);
        assertEquals(1.0, s3, 1e-9);
        // 1착 확률은 그대로 (i 1착 = Σ_j o2[i][j])
        double first0 = 0;
        for (int j = 0; j < n; j++) first0 += o2[0][j];
        assertEquals(p[0], first0, 1e-9);
        // 2번 말 1착 뒤 1번 말 2착: Harville 0.2·0.45/0.8 = 0.1125 보다 낮다
        assertTrue(o2[1][0] < 0.2 * 0.45 / 0.8, "강한 말 2착 확률은 덜어 낸다: " + o2[1][0]);
        // 약한 말의 2착은 Harville 보다 높다
        assertTrue(o2[0][7] > 0.45 * 0.02 / 0.55);
    }
}
