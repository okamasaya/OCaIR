package org.digloq.history;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import org.json.*;

// Only for canonical, bundled Python fixtures. Not an importer for external JSON.
final class Probe {
    static void check(boolean ok) {
        if (!ok) throw new IllegalArgumentException("fixture mismatch");
    }
    static byte[] read(byte[] raw, int count, int depth) throws Exception {
        String text = new String(raw, StandardCharsets.UTF_8);
        JSONObject obj = new JSONObject(text);
        String hash = obj.getString("checksum");
        String body = text.replace(",\"checksum\":\"" + hash + "\"", "");
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));
        check(hash.length()==64 && body.length()<text.length());
        for (int i=0;i<32;i++)
            check((digest[i]&255)==Integer.parseInt(hash.substring(i*2,i*2+2),16));
        check("digloq.lab.transfer-2".equals(obj.getString("format")));
        check(obj.getInt("revision")==depth+1 && depth<=100);
        JSONArray ids = obj.getJSONArray("ancestors");
        check(ids.length()==depth);
        Set<UUID> seen = new HashSet<>();
        seen.add(UUID.fromString(obj.getString("revision_id")));
        for(int i=0;i<depth;i++) {
            UUID id=UUID.fromString(ids.getString(i));
            check(id.version()==4 && seen.add(id));
        }
        check(depth==0 ? obj.isNull("parent_revision_id") :
              ids.getString(0).equals(obj.getString("parent_revision_id")));
        byte[] data = Base64.getDecoder().decode(obj.getString("samples"));
        check(count>0 && count<=496 && data.length==count*90);
        ByteBuffer buf=ByteBuffer.wrap(data);
        boolean[] groups=new boolean[128];
        int start=0;
        for(int i=0;i<data.length;i+=90) {
            int c=data[i];
            check(c>0 && c<128 && Character.isLetterOrDigit(c));
            if(i==0 || c!=data[i-90]) {
                check(!groups[c]);
                groups[c]=true;
                start=i;
            }
            check(i-start<8*90);
            double r=buf.getDouble(i+2);
            check(r>0 && r<100000 && (data[i+1]==0 || (data[i+1]==1 && r==Math.rint(r))));
            for(int j=start;j<i;j+=90) {
                int k=2;
                while(k<90 && data[i+k]==data[j+k]) k++;
                check(k<90);
            }
        }
        return data;
    }
}
