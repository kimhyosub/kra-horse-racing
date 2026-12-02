package com.sub.gachima.domain;

import javax.persistence.*;

/** 출전마 한 두. 전날 예상 결과와 당일 계산에 쓸 요인값을 가진다. */
@Entity
@Table(name = "entry", uniqueConstraints = @UniqueConstraint(columnNames = {"race_id", "chul_no"}))
public class Entry {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "race_id")
    private Race race;

    @Column(name = "chul_no")
    private int chulNo;

    @Column(length = 20)
    private String hrNo;

    @Column(length = 40)
    private String hrName;

    @Column(length = 20)
    private String jkName;

    @Column(length = 20)
    private String trName;

    /** 직전 출전 후 일수 (첫 출전은 null) */
    private Double days;

    private boolean firstStart;

    /** 당일 모델 요인값 (JSON 배열, 당일 입력 요인은 null) */
    @Lob
    private String featuresJson;

    /** 전날 예상 근거: 사람이 읽는 기록 (최근 착순, 휴양일, 같은 거리 성적, 기수 승률 …) JSON */
    @Lob
    private String factsJson;

    /** 전날 예상 근거: 요인마다 이 말을 올린(+)/내린(-) 정도 JSON {"form3":0.18,...} */
    @Lob
    private String preWhyJson;

    public String getFactsJson() { return factsJson; }
    public void setFactsJson(String factsJson) { this.factsJson = factsJson; }
    public String getPreWhyJson() { return preWhyJson; }
    public void setPreWhyJson(String preWhyJson) { this.preWhyJson = preWhyJson; }

    /** 전날 예상 우승 확률 */
    private double preP;

    /** 전날 예상 순위 */
    private int preRank;

    /** 직접 넣은 결과에서 착순을 적지 않은 말 (4착 이하 등). 화면에는 '착외' */
    public static final int ORD_OUT = 99;

    /**
     * 실제로 달린 결과인가: 1착~출전 두수 안의 착순, 또는 우리가 넣은 착외(ORD_OUT).
     * 경주 전 출전취소·제외 말에 붙어 오는 94 같은 코드는 결과가 아니다 (이걸 결과로 보면 경주가 출발 전에 잠긴다)
     */
    public static boolean isResult(Integer ord, int field) {
        return ord != null && ord >= 1 && (ord <= field || ord == ORD_OUT);
    }

    /** 확정 착순 (경주 전 null) */
    private Integer finishOrd;

    /** 확정 단승 배당 */
    private Double finalOdds;

    /** 경주 복기: {"s1":초반 순위,"c4":4코너 순위,"g1":마지막 200m 초,"gap":1착과 기록 차 초} (결과 뒤 공식 기록) */
    @Lob
    private String runJson;
    public String getRunJson() { return runJson; }

    /** 말 비교: 전적·상금·마체중 흐름·기록·거래가·진료 (사람이 읽는 값) JSON */
    @Lob
    private String cmpJson;
    public String getCmpJson() { return cmpJson; }
    public void setCmpJson(String cmpJson) { this.cmpJson = cmpJson; }
    public void setRunJson(String runJson) { this.runJson = runJson; }

    public Long getId() { return id; }
    public Race getRace() { return race; }
    public void setRace(Race race) { this.race = race; }
    public int getChulNo() { return chulNo; }
    public void setChulNo(int chulNo) { this.chulNo = chulNo; }
    public String getHrNo() { return hrNo; }
    public void setHrNo(String hrNo) { this.hrNo = hrNo; }
    public String getHrName() { return hrName; }
    public void setHrName(String hrName) { this.hrName = hrName; }
    public String getJkName() { return jkName; }
    public void setJkName(String jkName) { this.jkName = jkName; }
    public String getTrName() { return trName; }
    public void setTrName(String trName) { this.trName = trName; }
    public Double getDays() { return days; }
    public void setDays(Double days) { this.days = days; }
    public boolean isFirstStart() { return firstStart; }
    public void setFirstStart(boolean firstStart) { this.firstStart = firstStart; }
    public String getFeaturesJson() { return featuresJson; }
    public void setFeaturesJson(String featuresJson) { this.featuresJson = featuresJson; }
    public double getPreP() { return preP; }
    public void setPreP(double preP) { this.preP = preP; }
    public int getPreRank() { return preRank; }
    public void setPreRank(int preRank) { this.preRank = preRank; }
    public Integer getFinishOrd() { return finishOrd; }
    public void setFinishOrd(Integer finishOrd) { this.finishOrd = finishOrd; }
    public Double getFinalOdds() { return finalOdds; }
    public void setFinalOdds(Double finalOdds) { this.finalOdds = finalOdds; }
}
