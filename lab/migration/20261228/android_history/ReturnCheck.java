package org.digloq.history;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

final class ReturnCheck {
    static Probe base(String name) throws Exception {
        try(InputStream in=Files.newInputStream(Paths.get("assets",name+".json"))) {
            return Exchange.read(in);
        }
    }
    static ReturnFile update(Probe p,String text) throws Exception {
        return ReturnFile.build(p,new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8)));
    }
    static void reject(Probe p,String text) throws Exception {
        try { update(p,text); throw new AssertionError("accepted invalid edit"); }
        catch(IllegalArgumentException expected) {}
    }
    static void run() throws Exception {
        Probe p=base("local");
        ReturnFile js=update(base("long"),new String(Files.readAllBytes(Paths.get("lab-js.json")),StandardCharsets.UTF_8));
        Files.write(Paths.get("js-return.json"),js.raw);
        String lab=new String(Files.readAllBytes(Paths.get("full.v2")),StandardCharsets.UTF_8);
        ReturnFile result=update(p,lab);
        Probe.check(result.next.revision==2 && result.next.samples.length==496*90);
        Files.write(Paths.get("return.json"),result.raw);
        Probe.check(update(result.next,lab)==null);
        reject(result.next,new String(Files.readAllBytes(Paths.get("local.v2")),StandardCharsets.UTF_8));
        reject(p,lab.replaceFirst("true","false"));
        reject(p,lab+"x");
        reject(p,lab.replaceFirst("true","1"));
        reject(p,lab.replaceFirst("1.0","0.0"));
        reject(p,lab.replaceFirst("1.1","1.0"));
        System.out.println("Return: max count, unchanged, deletion, mutation, invalid mask, ratio, duplicate OK");
    }
}
