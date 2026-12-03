package com.sub.gachima.web;

import com.sub.gachima.service.VisitCounter;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;

/** 관리자: 가치마 자체 방문 통계 */
@Controller
public class VisitController {

    private final VisitCounter counter;

    public VisitController(VisitCounter counter) { this.counter = counter; }

    @GetMapping("/admin/visits")
    public String visits(Model model) {
        model.addAttribute("r", counter.report(14, 7));
        return "visits";
    }
}
