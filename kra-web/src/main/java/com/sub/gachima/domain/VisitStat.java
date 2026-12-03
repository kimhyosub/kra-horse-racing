package com.sub.gachima.domain;

import javax.persistence.*;

/**
 * 방문 통계 (하루 단위 합계만). 개인을 알아볼 수 있는 값(IP·브라우저 정보)은 저장하지 않는다.
 * kind: pv(페이지뷰 합계) · uv(방문자 수) · page(화면별) · race(경주별) · ref(유입 경로) · dev(모바일/PC)
 */
@Entity
@Table(name = "visit_stat", uniqueConstraints = @UniqueConstraint(columnNames = {"day", "kind", "k"}))
public class VisitStat {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** yyyyMMdd (한국 시간) */
    @Column(length = 8, nullable = false)
    private String day;

    @Column(length = 8, nullable = false)
    private String kind;

    @Column(length = 120, nullable = false)
    private String k;

    private long cnt;

    public VisitStat() {}
    public VisitStat(String day, String kind, String k) { this.day = day; this.kind = kind; this.k = k; }

    public Long getId() { return id; }
    public String getDay() { return day; }
    public String getKind() { return kind; }
    public String getK() { return k; }
    public long getCnt() { return cnt; }
    public void setCnt(long cnt) { this.cnt = cnt; }
}
