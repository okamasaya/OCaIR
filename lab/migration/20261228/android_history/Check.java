package org.digloq.history;
import java.nio.file.*;
import java.util.Arrays;

public class Check {
    public static void main(String[] args) throws Exception {
        System.out.println(Probe.verify(name -> Files.readAllBytes(Paths.get("assets",name+".json")))+" plans OK");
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
