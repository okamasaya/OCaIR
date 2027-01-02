package org.digloq.history;
import java.nio.file.*;
import java.io.*;
import java.util.Arrays;

public class Check {
    public static void main(String[] args) throws Exception {
        System.out.println(Probe.verify(name -> Files.readAllBytes(Paths.get("assets",name+".json")))+" plans OK");
        for(String name:new String[]{"local","full","short","fork","new","mode","8-0","496-0","496-100"}) {
            byte[] bytes=Files.readAllBytes(Paths.get("assets",name+".json"));
            Probe p=Exchange.read(new ByteArrayInputStream(bytes));
            try(OutputStream out=Files.newOutputStream(Paths.get(name+".v2"))) {
                Exchange.legacy(p,out);
            }
            String text=new String(bytes,"UTF-8");
            for(byte[] bad:new byte[][]{new byte[65537],(text+" ").getBytes("UTF-8"),
                ("{\"extra\":1,"+text.substring(1)).getBytes("UTF-8"),
                text.replace("負荷試験","変更").getBytes("UTF-8"),
                Arrays.copyOf(bytes,bytes.length-1)}) {
                try { Exchange.read(new ByteArrayInputStream(bad)); throw new AssertionError("accepted"); }
                catch(Exception expected) {}
            }
        }
        byte[] previous=null;
        for (int[] test:new int[][]{{8,0},{496,0},{496,100}}) {
            int n=test[0],h=test[1];
            byte[] raw=Files.readAllBytes(Paths.get("assets/"+n+"-"+h+".json"));
            byte[] data=Probe.read(raw,n,h);
            if(h==100) Probe.check(Arrays.equals(previous,data));
            previous=data;
            raw[raw.length-5]^=1;
            try { Probe.read(raw,n,h); throw new AssertionError("corrupt data accepted"); }
            catch(Exception expected) {}
            System.out.println(n+"/"+h+" OK "+raw.length+" B");
        }
    }
}
