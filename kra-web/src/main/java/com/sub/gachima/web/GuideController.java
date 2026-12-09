package com.sub.gachima.web;

import com.sub.gachima.domain.Post;
import com.sub.gachima.service.Markdown;
import com.sub.gachima.service.PostService;
import com.sub.gachima.service.UploadService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.multipart.MultipartFile;
import java.util.Collections;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

/** 가이드(읽을거리): 누구나 읽기, 관리자만 쓰기·고치기 (/admin/posts) */
@Controller
public class GuideController {

    private final PostService posts;
    private final UploadService uploads;
    private final SiteInfo site;
    private final com.sub.gachima.service.DailyReviewService daily;

    public GuideController(PostService posts, UploadService uploads, SiteInfo site, com.sub.gachima.service.DailyReviewService daily) {
        this.posts = posts; this.uploads = uploads; this.site = site; this.daily = daily;
    }

    @GetMapping("/guide")
    public String list(@RequestParam(required = false) String cat, Model model) {
        if (cat != null && !Post.CATS.containsKey(cat)) cat = null;
        model.addAttribute("posts", posts.published(cat));
        model.addAttribute("cat", cat);
        model.addAttribute("cats", Post.CATS);
        if (cat == null) {   // 전체: 묶음별 (최신 총평 → 데이터 분석 → 기초 가이드). 총평이 쌓여도 기초 글이 묻히지 않게
            java.util.List<Post> w = posts.published("weekly"), d = posts.published("daily");
            model.addAttribute("weekly", w.isEmpty() ? null : w.get(0));
            model.addAttribute("daily", d.size() > 3 ? d.subList(0, 3) : d);
            model.addAttribute("analysis", posts.published("analysis"));
            model.addAttribute("basic", posts.published("basic"));
        }
        return "guide-list";
    }

    @GetMapping("/guide/{slug}")
    public String read(@PathVariable String slug, Model model, Authentication auth, javax.servlet.http.HttpServletResponse res) {
        Post p = posts.bySlug(slug).orElse(null);
        boolean admin = auth != null && auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN"));
        if (p == null || (!p.isPublished() && !admin)) {   // 옛 주소·오타·비공개 글: 사이트 모양 그대로 안내 (영어 오류 화면 대신)
            res.setStatus(HttpStatus.NOT_FOUND.value());
            java.util.List<Post> b = posts.published("basic");
            model.addAttribute("basic", b.size() > 3 ? b.subList(0, 3) : b);
            return "guide-404";
        }
        model.addAttribute("p", p);
        model.addAttribute("html", Markdown.toHtml(p.getBody()));
        model.addAttribute("desc", p.getSummary() != null && !p.getSummary().isEmpty() ? p.getSummary() : Markdown.plain(p.getBody(), 150));
        // 앞뒤 글: 기초 가이드는 읽는 순서대로 '다음 편', 나머지(총평·분석)는 날짜순 '이전 글 · 다음 글'
        java.util.List<Post> same = posts.published(p.getCategory());
        int at = -1;
        for (int i = 0; i < same.size(); i++) if (same.get(i).getId().equals(p.getId())) at = i;
        Post older = null, newer = null;
        if (at >= 0) {
            if ("basic".equals(p.getCategory())) { newer = at + 1 < same.size() ? same.get(at + 1) : null; older = at > 0 ? same.get(at - 1) : null; }
            else { older = at + 1 < same.size() ? same.get(at + 1) : null; newer = at > 0 ? same.get(at - 1) : null; }
        }
        model.addAttribute("prev", older);
        model.addAttribute("next", newer);
        model.addAttribute("isBasic", "basic".equals(p.getCategory()));
        java.util.List<Post> others = new java.util.ArrayList<>();
        for (Post o : same) if (!o.getId().equals(p.getId()) && o != older && o != newer) others.add(o);
        model.addAttribute("others", others.size() > 4 ? others.subList(0, 4) : others);
        if (p.getCover() != null) model.addAttribute("ogImage", p.getCover().startsWith("http") ? p.getCover() : site.get().url + p.getCover());
        return "guide";
    }

    // ---------------- 관리자: 글쓰기 ----------------

    @GetMapping("/admin/posts")
    public String admin(Model model) {
        model.addAttribute("posts", posts.all());
        return "post-admin";
    }

    @GetMapping("/admin/posts/new")
    public String create(Model model) {
        model.addAttribute("p", new Post());
        return "post-edit";
    }

    @GetMapping("/admin/posts/{id}")
    public String edit(@PathVariable long id, Model model) {
        model.addAttribute("p", posts.byId(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "글이 없습니다")));
        return "post-edit";
    }

    @PostMapping("/admin/posts")
    public String save(@RequestParam(required = false) Long id, @RequestParam String slug, @RequestParam String title,
                       @RequestParam(required = false) String summary, @RequestParam(required = false) String body,
                       @RequestParam(defaultValue = "false") boolean published, @RequestParam(defaultValue = "100") int sortOrder,
                       @RequestParam(required = false) String cover, @RequestParam(required = false) String category,
                       Model model, RedirectAttributes ra) {
        try {
            Post p = posts.save(id, slug, title, summary, body, published, sortOrder, cover, category);
            ra.addFlashAttribute("msg", published ? "저장했습니다 (공개)" : "저장했습니다 (비공개 초안)");
            return "redirect:/guide/" + p.getSlug();
        } catch (IllegalArgumentException e) {
            Post p = id == null ? new Post() : posts.byId(id).orElse(new Post());
            p.setSlug(slug); p.setTitle(title); p.setSummary(summary); p.setBody(body); p.setPublished(published); p.setSortOrder(sortOrder); p.setCover(cover); p.setCategory(category);
            model.addAttribute("p", p);
            model.addAttribute("error", e.getMessage());
            return "post-edit";
        }
    }

    /** 글쓰기 화면의 이미지 올리기 → {"url": "/uploads/…"} 또는 {"error": "…"} */
    @PostMapping(value = "/admin/posts/upload", produces = "application/json;charset=UTF-8")
    @ResponseBody
    public ResponseEntity<Map<String, String>> upload(@RequestParam("file") MultipartFile file) {
        try {
            return ResponseEntity.ok(Collections.singletonMap("url", uploads.save(file)));
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().body(Collections.singletonMap("error", e.getMessage()));
        } catch (java.io.IOException e) {
            return ResponseEntity.status(500).body(Collections.singletonMap("error", "저장 실패: " + e.getMessage()));
        }
    }

    @PostMapping("/admin/posts/{id}/delete")
    public String delete(@PathVariable long id, RedirectAttributes ra) {
        posts.delete(id);
        ra.addFlashAttribute("msg", "글을 지웠습니다");
        return "redirect:/admin/posts";
    }

    /** 일간 총평을 지금 만들기 (최근 7일, 밤 23:10 자동과 같은 일) */
    @PostMapping("/admin/posts/daily")
    public String dailyNow(RedirectAttributes ra) {
        daily.nightly();
        ra.addFlashAttribute("msg", "최근 7일 일간 총평을 만들었습니다 (운영자가 고친 글은 그대로 둠)");
        return "redirect:/admin/posts";
    }
}
