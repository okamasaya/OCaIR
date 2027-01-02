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
    static Probe parse(byte[] raw) throws Exception {
        String text = new String(raw, StandardCharsets.UTF_8);
        JSONObject obj = new JSONObject(text);
        String hash = obj.getString("checksum");
        String body = text.replace(",\"checksum\":\"" + hash + "\"", "");
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));
        check(hash.length()==64 && body.length()<text.length());
        for (int i=0;i<32;i++)
            check((digest[i]&255)==Integer.parseInt(hash.substring(i*2,i*2+2),16));
        check("digloq.lab.transfer-2".equals(obj.getString("format")));
        int depth=obj.getJSONArray("ancestors").length();
        check(depth<=100 && obj.getLong("revision")>depth);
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
        int count=data.length/90;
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
        return new Probe(obj,data);
    }

    final byte[] samples;
    final String profile, mode, checksum;
    final long revision;
    final String name;
    final List<String> lineage=new ArrayList<>();

    private Probe(JSONObject obj,byte[] data) throws JSONException {
        samples=data;
        profile=obj.getString("profile_id");
        mode=obj.getString("preprocessing");
        checksum=obj.getString("checksum");
        name=obj.getString("name");
        revision=obj.getLong("revision");
        lineage.add(obj.getString("revision_id"));
        JSONArray ids=obj.getJSONArray("ancestors");
        for(int i=0;i<ids.length();i++) lineage.add(ids.getString(i));
    }

    static byte[] read(byte[] raw,int count,int depth) throws Exception {
        Probe p=parse(raw);
        check(p.samples.length==90*count && p.lineage.size()==depth+1);
        return p.samples;
    }

    // Match numeric equality of 1 and 1.0, ignoring only the integer marker.
    private static final class Key {
        final byte[] a;
        final int offset;
        Key(byte[] data,int i) { a=data; offset=i; }
        public int hashCode() {
            int h=a[offset];
            for(int k=2;k<90;k++) h=h*31+a[offset+k];
            return h;
        }
        public boolean equals(Object other) {
            if(!(other instanceof Key)) return false;
            Key b=(Key)other;
            if(a[offset]!=b.a[b.offset]) return false;
            for(int k=2;k<90;k++) if(a[offset+k]!=b.a[b.offset+k]) return false;
            return true;
        }
    }

    static final class Plan {
        String relation,action;
        int added,removed; long common;
        void verify(JSONArray test) throws JSONException {
            check(relation.equals(test.getString(3)) && action.equals(test.getString(4))
                  && added==test.getInt(5) && removed==test.getInt(6) && common==test.getInt(7));
        }
    }

    Plan compare(Probe incoming,boolean dirty) {
        Plan p=new Plan();
        p.added=incoming.samples.length/90;
        if(!profile.equals(incoming.profile)) {
            p.relation="new";
            p.action="add";
            return p;
        }
        p.relation="unknown";
        Map<String,Integer> index=new HashMap<>();
        for(int j=0;j<incoming.lineage.size();j++) index.put(incoming.lineage.get(j),j);
        for(int i=0;i<lineage.size();i++) {
            Integer j=index.get(lineage.get(i));
            if(j==null) continue;
            p.common=revision-i;
            check(p.common==incoming.revision-j);
            for(int k=1;i+k<lineage.size() && j+k<incoming.lineage.size();k++)
                check(lineage.get(i+k).equals(incoming.lineage.get(j+k)));
            p.relation=i==0 ? (j==0 ? "same" : "descendant") : (j==0 ? "older" : "branch");
            break;
        }
        if(p.relation.equals("same")) {
            check(checksum.equals(incoming.checksum));
            p.action="unchanged";
        } else if(dirty) p.action="copy_unsaved";
        else if(!mode.equals(incoming.mode)) p.action="copy_preprocessing";
        else p.action=p.relation.equals("descendant") ? "replace" : "copy_history";
        Set<Key> old=new HashSet<>();
        for(int i=0;i<samples.length;i+=90) old.add(new Key(samples,i));
        for(int i=0;i<incoming.samples.length;i+=90)
            if(old.remove(new Key(incoming.samples,i))) p.added--;
        p.removed=old.size();
        return p;
    }

    interface Assets { byte[] load(String name) throws Exception; }

    static int verify(Assets files) throws Exception {
        JSONArray tests=new JSONArray(new String(files.load("plans"),StandardCharsets.UTF_8));
        check(tests.length()==8);
        for(int i=0;i<tests.length();i++) {
            JSONArray t=tests.getJSONArray(i);
            Probe local=parse(files.load(t.getString(0)));
            local.compare(parse(files.load(t.getString(1))),t.getBoolean(2)).verify(t);
        }
        return tests.length();
    }
}
