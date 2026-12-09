package com.sub.gachima;

import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.*;
import java.util.stream.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * 가이드 글 파일(guides/*.md) 지키기.
 * 1) 서버는 version 이 올라간 글만 다시 넣는다 → 내용을 고치고 version 을 안 올리면 고친 글이 사이트에 안 나간다.
 *    그래서 'slug version 해시' 를 guide-hashes.txt 에 적어 두고, 같은 version 인데 내용이 다르면 실패시킨다.
 *    글을 고쳤으면: version 을 올리고, 실패 메시지에 나온 줄로 guide-hashes.txt 를 바꾼다.
 * 2) 제목·요약에 원 단위 금액을 쓰지 않는다 (적중 건수·회수율로).
 */
class GuideFilesTest {

    static final Path DIR = Paths.get("src/main/resources/guides");
    static final Path HASHES = Paths.get("src/test/resources/guide-hashes.txt");
    static final Pattern VER = Pattern.compile("(?m)^version:[ \\t]*([0-9]+)[ \\t\\r]*$");
    static final Pattern WON = Pattern.compile("[0-9][0-9,]*[ \\t]*원");

    static String norm(String s) {
        return Arrays.stream(s.replace("\r\n", "\n").split("\n", -1))
                .filter(l -> !l.startsWith("version:")).collect(Collectors.joining("\n"));
    }

    static String sha1(String s) throws Exception {
        byte[] d = MessageDigest.getInstance("SHA-1").digest(s.getBytes(StandardCharsets.UTF_8));
        StringBuilder b = new StringBuilder();
        for (byte x : d) b.append(String.format("%02x", x));
        return b.toString();
    }

    @Test
    void editedGuideMustBumpVersion() throws Exception {
        Map<String, String> known = new HashMap<>();
        for (String l : Files.readAllLines(HASHES, StandardCharsets.UTF_8)) {
            String[] p = l.trim().split("[ \\t]+");
            if (p.length == 3 && !l.startsWith("#")) known.put(p[0] + " " + p[1], p[2]);
        }
        List<String> bad = new ArrayList<>();
        try (Stream<Path> fs = Files.list(DIR)) {
            for (Path f : fs.filter(x -> x.toString().endsWith(".md")).sorted().collect(Collectors.toList())) {
                String s = new String(Files.readAllBytes(f), StandardCharsets.UTF_8);
                Matcher m = VER.matcher(s);
                String slug = f.getFileName().toString().replace(".md", "");
                String key = slug + " " + (m.find() ? m.group(1) : "1");
                String h = sha1(norm(s));
                String was = known.get(key);
                if (was == null) bad.add("새 글이나 새 판: guide-hashes.txt 에 추가 → " + key + " " + h);
                else if (!was.equals(h)) bad.add(slug + ": 내용이 바뀌었는데 version 이 그대로입니다. version 을 올리고 → " + slug + " <새 version> " + h);
            }
        }
        assertTrue(bad.isEmpty(), String.join("\n", bad));
    }

    @Test
    void noWonAmountInTitleOrSummary() throws Exception {
        List<String> bad = new ArrayList<>();
        try (Stream<Path> fs = Files.list(DIR)) {
            for (Path f : fs.filter(x -> x.toString().endsWith(".md")).collect(Collectors.toList()))
                for (String l : Files.readAllLines(f, StandardCharsets.UTF_8))
                    if ((l.startsWith("title:") || l.startsWith("summary:")) && WON.matcher(l).find()) bad.add(f.getFileName() + ": " + l);
        }
        assertTrue(bad.isEmpty(), "제목·요약에 원 단위 금액:\n" + String.join("\n", bad));
    }
}
