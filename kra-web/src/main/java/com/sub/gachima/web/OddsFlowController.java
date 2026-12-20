package com.sub.gachima.web;

import com.sub.gachima.service.OddsFlowService;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

/** 배당 흐름. /admin 아래라 주인만 본다 */
@Controller
public class OddsFlowController {

    private final OddsFlowService flows;

    public OddsFlowController(OddsFlowService flows) { this.flows = flows; }

    @GetMapping("/admin/flow")
    public String flow(@RequestParam(required = false) String date, Model model) {
        model.addAttribute("p", flows.page(date));
        return "flow";
    }
}
