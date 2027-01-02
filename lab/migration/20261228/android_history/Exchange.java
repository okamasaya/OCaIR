package org.digloq.history;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.json.*;

// External input must match the exact Python transfer-2 encoder.
final class Exchange {
    static final int LIMIT=65536;
    static void require(boolean ok) {
        if(!ok) throw new IllegalArgumentException("invalid history file");
    }
    static String id(String s) {
        UUID u=UUID.fromString(s);
        require(u.version()==4 && u.variant()==2 && u.toString().equals(s));
        return "\""+s+"\"";
    }
    static String quoteName(String name) {
        require(!name.trim().isEmpty() && name.codePointCount(0,name.length())<=48);
        for(int i=0;i<name.length();) {
            int c=name.codePointAt(i);
            int t=Character.getType(c);
            require(c==32 || (t!=Character.UNASSIGNED && t!=Character.CONTROL &&
                t!=Character.FORMAT && t!=Character.PRIVATE_USE && t!=Character.SURROGATE &&
                !Character.isSpaceChar(c)));
            i+=Character.charCount(c);
        }
        return "\""+name.replace("\\","\\\\").replace("\"","\\\"")+"\"";
    }
    static Probe read(InputStream in) throws Exception {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        byte[] block=new byte[4096];
        int n;
        while((n=in.read(block))!=-1) {
            require(n>0 && out.size()+n<=LIMIT);
            out.write(block,0,n);
        }
        byte[] raw=out.toByteArray();
        String text=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(raw)).toString();
        // Reject excessive nesting before invoking the recursive JSON parser.
        int opens=0;
        boolean quoted=false;
        for(int i=0;i<text.length();i++) {
            char c=text.charAt(i);
            if(quoted && c=='\\') i++;
            else if(c=='"') quoted=!quoted;
            else if(!quoted && (c=='{' || c=='[')) require(++opens<=2);
            else if(!quoted) require(c!='/' && c!='#' && c!='\'');
        }
        JSONObject o=new JSONObject(text);
        JSONArray ids=o.getJSONArray("ancestors");
        long revision=o.getLong("revision");
        require(revision>ids.length() && revision<=9007199254740991L && ids.length()<=100);
        require((revision==1)==(ids.length()==0));
        StringJoiner ancestors=new StringJoiner(",");
        for(int i=0;i<ids.length();i++) ancestors.add(id(ids.getString(i)));
        String mode=o.getString("preprocessing");
        require(Arrays.asList("unknown","desktop-floor-1","studio-midpoint-1").contains(mode));
        String hash=o.getString("checksum");
        require(hash.matches("[0-9a-f]{64}"));
        String payload=o.getString("samples");
        require(payload.length()<=59520 && payload.length()%120==0 && payload.matches("[a-zA-Z0-9+/]+"));
        String canonical="{\"ancestors\":["+ancestors+"],\"checksum\":\""+hash+
            "\",\"format\":\"digloq.lab.transfer-2\",\"name\":"+quoteName(o.getString("name"))+
            ",\"parent_revision_id\":"+(revision==1?"null":id(ids.getString(0)))+
            ",\"preprocessing\":\""+mode+"\",\"profile_id\":"+id(o.getString("profile_id"))+
            ",\"revision\":"+revision+",\"revision_id\":"+id(o.getString("revision_id"))+
            ",\"samples\":\""+payload+"\"}";
        require(canonical.equals(text));
        return Probe.parse(raw);
    }
    // Stream one sample at a time to the user-selected document.
    static void legacy(Probe p,OutputStream out) throws IOException {
        BufferedWriter w=new BufferedWriter(new OutputStreamWriter(out,StandardCharsets.UTF_8));
        w.write("{\"version\":2,\"entries\":[");
        byte[] data=p.samples;
        ByteBuffer buf=ByteBuffer.wrap(data);
        for(int i=0;i<data.length;i+=90) {
            if(i==0 || data[i]!=data[i-90]) {
                if(i>0) w.write("]],");
                w.write("[\""+(char)data[i]+"\",[");
            } else w.write(",");
            w.write("{\"mask\":[");
            for(int j=0;j<640;j++) {
                if(j>0) w.write(",");
                w.write((data[i+10+j/8] & (128>>(j%8)))==0?"false":"true");
            }
            double ratio=buf.getDouble(i+2);
            w.write("],\"ratio\":"+(data[i+1]==1?Long.toString((long)ratio):Double.toString(ratio))+"}");
        }
        w.write("]]]}");
        w.flush();
    }
}
