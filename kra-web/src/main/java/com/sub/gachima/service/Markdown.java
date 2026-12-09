package com.sub.gachima.service;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 가이드 글용 아주 작은 마크다운 → HTML. HTML 은 먼저 전부 이스케이프하므로 본문에 태그를 써도 그대로 글자로 나온다.
 * 지원: ![설명](이미지 주소) 한 줄이면 설명 달린 그림, # ## ### 제목, 빈 줄로 문단, - / 1. 목록, > 인용, --- 구분선, | 표 |, **굵게**, `코드`, [글](주소)
 */
public final class Markdown {
    private Markdown() {}

    private static final Pattern BOLD = Pattern.compile("\\*\\*(.+?)\\*\\*");
    private static final Pattern CODE = Pattern.compile("`([^`]+)`");
    private static final Pattern IMG_LINE = Pattern.compile("!\\[([^\\]]*)]\\(((?:https?://|/)[^)\\s]*)\\)");
    private static final Pattern IMG = Pattern.compile("!\\[([^\\]]*)]\\(((?:https?://|/)[^)\\s]*)\\)");
    /** 숫자만 있는 표 칸(15, 598%, 6 · 0, 27 (60%), **16**): 오른쪽 정렬해 자릿수를 맞춘다 */
    private static final Pattern NUMCELL = Pattern.compile("[0-9.,%·()+~/*\\s\\-−]*[0-9][0-9.,%·()+~/*\\s\\-−]*");
    private static final Pattern LINK = Pattern.compile("\\[([^\\]]+)]\\(((?:https?://|/)[^)\\s]*)\\)");

    public static String toHtml(String md) {
        if (md == null) return "";
        String[] lines = md.replace("\r\n", "\n").replace('\r', '\n').split("\n", -1);
        StringBuilder out = new StringBuilder();
        List<String> para = new ArrayList<>();
        int i = 0, figs = 0;
        while (i < lines.length) {
            String l = lines[i], t = l.trim();
            if (t.isEmpty()) { flush(out, para); i++; continue; }
            Matcher im = IMG_LINE.matcher(t);
            if (im.matches()) {
                flush(out, para);
                String alt = esc(im.group(1)), src = esc(im.group(2));
                int[] wh = size(im.group(2));
                // 첫 그림은 첫 화면에 보이므로 바로 받고, 크기를 적어 그림이 뜰 때 글이 밀리지 않게
                out.append("<figure><img src=\"").append(src).append("\" alt=\"").append(alt).append('"')
                   .append(wh == null ? "" : " width=\"" + wh[0] + "\" height=\"" + wh[1] + "\"")
                   .append(figs++ == 0 ? " fetchpriority=\"high\">" : " loading=\"lazy\">");
                String big = " <a class=\"fig-big\" href=\"" + src + "\" target=\"_blank\" rel=\"noopener\">크게 보기</a>";
                if (!alt.isEmpty()) out.append("<figcaption>").append(inline(im.group(1))).append(big).append("</figcaption>");
                else out.append("<figcaption>").append(big.trim()).append("</figcaption>");
                out.append("</figure>\n");
                i++; continue;
            }
            if (t.matches("#{1,3} .+")) {
                flush(out, para);
                int lv = t.indexOf(' ');
                int h = lv + 1;   // # → h2 (페이지 제목이 h1)
                out.append("<h").append(h).append('>').append(inline(t.substring(lv + 1).trim())).append("</h").append(h).append(">\n");
                i++; continue;
            }
            if (t.matches("-{3,}")) { flush(out, para); out.append("<hr>\n"); i++; continue; }
            if (t.startsWith(">")) {
                flush(out, para);
                StringBuilder q = new StringBuilder();
                while (i < lines.length && lines[i].trim().startsWith(">")) {
                    if (q.length() > 0) q.append("<br>");
                    q.append(inline(lines[i].trim().substring(1).trim()));
                    i++;
                }
                out.append("<blockquote>").append(q).append("</blockquote>\n");
                continue;
            }
            if (t.matches("[-*] .+") || t.matches("\\d+\\. .+")) {
                flush(out, para);
                boolean ol = t.matches("\\d+\\. .+");
                out.append(ol ? "<ol>\n" : "<ul>\n");
                while (i < lines.length) {
                    String x = lines[i].trim();
                    if (ol ? !x.matches("\\d+\\. .+") : !x.matches("[-*] .+")) break;
                    out.append("<li>").append(inline(x.substring(x.indexOf(' ') + 1).trim())).append("</li>\n");
                    i++;
                }
                out.append(ol ? "</ol>\n" : "</ul>\n");
                continue;
            }
            if (t.startsWith("|") && i + 1 < lines.length && lines[i + 1].trim().matches("\\|?\\s*:?-{2,}.*")) {
                flush(out, para);
                out.append("<div class=\"post-table\"><table>\n<thead><tr>");
                for (String c : cells(t)) out.append("<th>").append(inline(c)).append("</th>");
                out.append("</tr></thead>\n<tbody>\n");
                i += 2;
                while (i < lines.length && lines[i].trim().startsWith("|")) {
                    out.append("<tr>");
                    for (String c : cells(lines[i].trim())) out.append(NUMCELL.matcher(c.trim()).matches() ? "<td class=\"n\">" : "<td>").append(inline(c)).append("</td>");
                    out.append("</tr>\n");
                    i++;
                }
                out.append("</tbody></table></div>\n");
                continue;
            }
            para.add(t);
            i++;
        }
        flush(out, para);
        return out.toString();
    }

    private static List<String> cells(String row) {
        String r = row.trim();
        if (r.startsWith("|")) r = r.substring(1);
        if (r.endsWith("|")) r = r.substring(0, r.length() - 1);
        List<String> l = new ArrayList<>();
        for (String c : r.split("\\|", -1)) l.add(c.trim());
        return l;
    }

    private static void flush(StringBuilder out, List<String> para) {
        if (para.isEmpty()) return;
        out.append("<p>");
        for (int k = 0; k < para.size(); k++) { if (k > 0) out.append(' '); out.append(inline(para.get(k))); }
        out.append("</p>\n");
        para.clear();
    }

    private static final java.util.Map<String, int[]> SIZES = new java.util.concurrent.ConcurrentHashMap<>();

    /** 사이트 안 그림(/guide-img/…, static 폴더)의 가로·세로. 못 읽으면 null */
    static int[] size(String src) {
        if (src == null || !src.startsWith("/") || src.contains("..")) return null;
        int[] got = SIZES.computeIfAbsent(src, k -> {
            try (java.io.InputStream in = Markdown.class.getResourceAsStream("/static" + k)) {
                if (in == null) return new int[0];
                try (javax.imageio.stream.ImageInputStream ii = javax.imageio.ImageIO.createImageInputStream(in)) {
                    java.util.Iterator<javax.imageio.ImageReader> rs = javax.imageio.ImageIO.getImageReaders(ii);
                    if (!rs.hasNext()) return new int[0];
                    javax.imageio.ImageReader r = rs.next();
                    try { r.setInput(ii); return new int[]{r.getWidth(0), r.getHeight(0)}; } finally { r.dispose(); }
                }
            } catch (Exception e) { return new int[0]; }
        });
        return got.length == 2 ? got : null;
    }

    static String esc(String s) {
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
    }

    static String inline(String s) {
        String x = esc(s);
        Matcher mi = IMG.matcher(x);
        StringBuffer bi = new StringBuffer();
        while (mi.find())
            mi.appendReplacement(bi, Matcher.quoteReplacement("<img class=\"inline\" src=\"" + mi.group(2) + "\" alt=\"" + mi.group(1) + "\" loading=\"lazy\">"));
        mi.appendTail(bi);
        x = bi.toString();
        x = CODE.matcher(x).replaceAll("<code>$1</code>");
        x = BOLD.matcher(x).replaceAll("<b>$1</b>");
        Matcher m = LINK.matcher(x);
        StringBuffer b = new StringBuffer();
        while (m.find()) {
            String url = m.group(2), ext = url.startsWith("http") ? " rel=\"noopener\" target=\"_blank\"" : "";
            m.appendReplacement(b, Matcher.quoteReplacement("<a href=\"" + url + "\"" + ext + ">" + m.group(1) + "</a>"));
        }
        m.appendTail(b);
        return b.toString();
    }

    /** 목록·검색 설명용: 마크다운 기호를 뺀 앞부분 */
    public static String plain(String md, int max) {
        if (md == null) return "";
        String s = md.replaceAll("!\\[[^\\]]*]\\([^)]*\\)", "").replaceAll("(?m)^\\s*\\|?[\\s:|-]*-{2,}[\\s:|-]*$", "").replaceAll("(?m)^#{1,3} |^[-*>] |^\\d+\\. |\\*\\*|`|\\|", "").replaceAll("\\[([^\\]]+)]\\([^)]*\\)", "$1")
                .replaceAll("\\s+", " ").trim();
        return s.length() <= max ? s : s.substring(0, max - 1) + "…";
    }
}
