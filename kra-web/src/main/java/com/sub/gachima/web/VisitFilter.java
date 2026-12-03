package com.sub.gachima.web;

import com.sub.gachima.service.VisitCounter;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;

/** 공개 화면이 정상(200)으로 나간 GET 요청만 방문 통계에 센다. 통계 오류가 화면을 막지 않게 전부 감싼다. */
@Component
public class VisitFilter extends OncePerRequestFilter {

    private final VisitCounter counter;

    public VisitFilter(VisitCounter counter) { this.counter = counter; }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        chain.doFilter(req, res);
        try {
            if (!"GET".equals(req.getMethod()) || res.getStatus() != 200) return;
            String ct = res.getContentType();
            if (ct == null || !ct.startsWith("text/html")) return;
            String ip = req.getHeader("CF-Connecting-IP");
            if (ip == null) ip = req.getHeader("X-Forwarded-For");
            if (ip == null) ip = req.getRemoteAddr();
            counter.record(req.getRequestURI(), req.getParameter("mode"), req.getHeader("Referer"),
                    req.getServerName(), req.getHeader("User-Agent"), ip);
        } catch (Exception ignore) {
            // 통계는 부가 기능
        }
    }
}
