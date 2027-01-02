package org.digloq.history;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import static org.digloq.history.Exchange.require;

/** Strict streaming reader for compact JSON.stringify output of Lab 0.6. */
final class ReturnFile {
    final byte[] raw;
    final Probe next;
    final String changes;

    private ReturnFile(byte[] bytes,String labels) throws Exception {
        raw=bytes;
        next=Exchange.read(new ByteArrayInputStream(raw));
        changes=labels;
    }

    private static final class Reader {
        final InputStream in;
        int c, size;
        Reader(InputStream source) throws IOException {
            in=new BufferedInputStream(source);
            advance();
        }
        void advance() throws IOException {
            c=in.read();
            require(++size<=2200001);
        }
        boolean take(int expected) throws IOException {
            if(c!=expected) return false;
            advance();
            return true;
        }
        void literal(String s) throws IOException {
            for(int i=0;i<s.length();i++) require(take(s.charAt(i)));
        }
        double ratio() throws IOException {
            literal("ratio\":");
            StringBuilder value=new StringBuilder();
            while(c!=',' && c!='}') {
                require(c>=0 && value.length()<32);
                value.append((char)c);
                advance();
            }
            String s=value.toString();
            require(s.matches("(0|[1-9][0-9]*)([.][0-9]+)?([eE][+-]?[0-9]+)?"));
            double d=Double.parseDouble(s);
            require(d>0 && d<100000);
            return d;
        }
        void mask(byte[] data,int offset) throws IOException {
            literal("mask\":[");
            for(int i=0;i<640;i++) {
                if(i!=0) require(take(','));
                if(c=='t') {
                    literal("true");
                    data[offset+i/8]|=128>>(i%8);
                } else literal("false");
            }
            require(take(']'));
        }
    }

    static ReturnFile build(Probe base,InputStream source) throws Exception {
        Reader r=new Reader(source);
        ByteBuffer buffer=ByteBuffer.allocate(496*90);
        byte[] data=buffer.array();
        boolean[] seen=new boolean[128];
        StringJoiner changes=new StringJoiner("、");
        int pos=0,old=0;
        r.literal("{\"version\":2,\"entries\":[");
        do {
            r.literal("[\"");
            int label=r.c;
            require(label>0 && label<128 && Character.isLetterOrDigit(label) && !seen[label]);
            seen[label]=true;
            r.advance();
            r.literal("\",[");
            int n=0,added=0;
            do {
                require(++n<=8 && pos<data.length);
                r.literal("{\"");
                double ratio;
                if(r.c=='r') {
                    ratio=r.ratio();
                    r.literal(",\"");
                    r.mask(data,pos+10);
                } else {
                    r.mask(data,pos+10);
                    r.literal(",\"");
                    ratio=r.ratio();
                }
                require(r.take('}'));
                data[pos]=(byte)label;
                buffer.putDouble(pos+2,ratio);
                if(old<base.samples.length && base.samples[old]==label) {
                    for(int k=2;k<90;k++) require(data[pos+k]==base.samples[old+k]);
                    data[pos+1]=base.samples[old+1];
                    old+=90;
                } else {
                    require(old==base.samples.length || n>1);
                    added++;
                }
                pos+=90;
            } while(r.take(','));
            r.literal("]]");
            if(added>0) changes.add((char)label+" +"+added);
        } while(r.take(','));
        r.literal("]}");
        require(r.c==-1 && old==base.samples.length);
        if(pos==old) return null;
        require(base.revision<9007199254740991L);
        StringJoiner ancestors=new StringJoiner(",");
        for(int i=0;i<Math.min(base.lineage.size(),100);i++)
            ancestors.add(Exchange.id(base.lineage.get(i)));
        String prefix="{\"ancestors\":["+ancestors+"]";
        String fields=",\"format\":\"digloq.lab.transfer-2\",\"name\":"+Exchange.quoteName(base.name)
            +",\"parent_revision_id\":"+Exchange.id(base.lineage.get(0))
            +",\"preprocessing\":\"unknown\",\"profile_id\":"+Exchange.id(base.profile)
            +",\"revision\":"+(base.revision+1)+",\"revision_id\":"+Exchange.id(UUID.randomUUID().toString())
            +",\"samples\":\""+Base64.getEncoder().encodeToString(Arrays.copyOf(data,pos))+"\"}";
        byte[] hash=MessageDigest.getInstance("SHA-256").digest((prefix+fields).getBytes(StandardCharsets.UTF_8));
        StringBuilder hex=new StringBuilder();
        for(byte b:hash) hex.append(Integer.toHexString(256+(b&255)).substring(1));
        String text=prefix+",\"checksum\":\""+hex+"\""+fields;
        return new ReturnFile(text.getBytes(StandardCharsets.UTF_8),changes.toString());
    }
}
