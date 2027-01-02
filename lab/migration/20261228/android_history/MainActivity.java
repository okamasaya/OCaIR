package org.digloq.history;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.os.*;
import android.widget.*;
import android.graphics.Color;
import java.io.*;
import java.util.Arrays;
import java.util.Locale;

public final class MainActivity extends Activity {
    private Probe active, pending;
    private Button open,save,clear,attach;
    private ReturnFile candidate;
    private TextView status;
    private boolean busy;
    private void controls(boolean lock) {
        busy=lock;
        run.setEnabled(!lock);
        open.setEnabled(!lock);
        save.setEnabled(!lock && active!=null);
        attach.setEnabled(!lock && active!=null);
        clear.setEnabled(!lock && active!=null);
    }
    private String title(Probe p) {
        return p.name+"  第"+p.revision+"版（"+p.samples.length/90+"件）";
    }
    private void choose(Probe export) {
        chooseFile(export==null?10:11,export,null);
    }
    private void chooseFile(int code,Probe export,ReturnFile file) {
        candidate=file;
        pending=export;
        controls(true);
        boolean writing=code==11 || code==13;
        Intent i=new Intent(!writing?Intent.ACTION_OPEN_DOCUMENT:Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        i.setType(!writing?"*/*":"application/json");
        if(export!=null) i.putExtra(Intent.EXTRA_TITLE,"Digloq-Lab-v2.json");
        if(file!=null) i.putExtra(Intent.EXTRA_TITLE,"Digloq-return.json");
        try { startActivityForResult(i,code); }
        catch(RuntimeException e) { candidate=null; pending=null; controls(false); notice("ファイル選択を開始できません。"); }
    }
    private void notice(String text) {
        Toast.makeText(this,text,Toast.LENGTH_LONG).show();
    }
    private void review(Probe p) {
        String message="受信："+title(p)+"\n前処理："+p.mode+"\n祖先："+(p.lineage.size()-1)+"件";
        boolean copy=false;
        if(active!=null) {
            Probe.Plan plan=active.compare(p,false);
            if(plan.action.equals("unchanged")) { notice("手元と同じ版です。"); return; }
            message+="\n手元："+title(active);
            if(plan.action.equals("add")) message+="\n別の用途です。";
            else {
                message+="\n受信のみ "+plan.added+"件 ／ 手元のみ "+plan.removed+"件";
                if(plan.common>0) message+="\n共通の第"+plan.common+"版";
                copy=plan.action.startsWith("copy");
                if(copy) message+="\n"+(plan.action.equals("copy_preprocessing")?"前処理が異なります。":
                    plan.relation.equals("branch")?"分岐しています。":
                    plan.relation.equals("older")?"過去の版です。":"履歴が足りません。");
            }
        }
        final boolean separate=copy;
        message+=copy?"\n手元を維持します。受信分だけを履歴なしで保存できます。":
            "\nメモリ上の見本を入れ替えます。自動保存しません。";
        new AlertDialog.Builder(this).setTitle("見本の確認").setMessage(message)
            .setNegativeButton("取消",null)
            .setPositiveButton(copy?"受信分をLab用に保存":"取り込む",(dialog,which)->{
                if(separate) choose(p);
                else { active=p; status.setText(title(p)); controls(false); }
            }).show();
    }
    private void reviewReturn(ReturnFile file) {
        if(isDestroyed() || isFinishing()) return;
        controls(false);
        if(file==null) { notice("追加なし。版は進みません。"); return; }
        new AlertDialog.Builder(this).setTitle("PCへ戻す見本の確認")
            .setMessage(title(active)+" → 第"+file.next.revision+"版\n追加："+file.changes+
                "\nLabには用途IDがありません。元の用途を確認してください。前処理は不明として保存します。PC側で別用途として扱われる場合があります。")
            .setNegativeButton("取消",null)
            .setPositiveButton("履歴付きで保存",(dialog,which)->chooseFile(13,null,file)).show();
    }
    @Override protected void onActivityResult(int code,int resultCode,Intent data) {
        super.onActivityResult(code,resultCode,data);
        if(!busy || (code<10 || code>13)) return;
        ReturnFile file=candidate;
        candidate=null;
        Probe export=pending;
        pending=null;
        if(resultCode!=RESULT_OK || data==null || data.getData()==null ||
            !"content".equals(data.getData().getScheme()) || (code==13)!=(file!=null) || (code==11)!=(export!=null)) {
            controls(false); return;
        }
        new Thread(()->{
            try {
                if(code==12) {
                    final ReturnFile update;
                    try(InputStream in=getContentResolver().openInputStream(data.getData())) {
                        update=ReturnFile.build(active,in);
                    }
                    runOnUiThread(()->reviewReturn(update));
                } else if(code==13) {
                    try(OutputStream out=getContentResolver().openOutputStream(data.getData(),"wt")) {
                        out.write(file.raw);
                    }
                    runOnUiThread(()->{
                        if(isDestroyed() || isFinishing()) return;
                        active=file.next;
                        status.setText(title(active));
                        controls(false);
                        notice("PC用の履歴付きJSONを保存しました。");
                    });
                } else if(export==null) {
                    final Probe incoming;
                    try(InputStream in=getContentResolver().openInputStream(data.getData())) {
                        incoming=Exchange.read(in);
                    }
                    runOnUiThread(()->{
                        if(isDestroyed() || isFinishing()) return;
                        controls(false);
                        try { review(incoming); }
                        catch(IllegalArgumentException bad) { notice("履歴の矛盾を検出しました。取り込みません。"); }
                    });
                } else {
                    try(OutputStream out=getContentResolver().openOutputStream(data.getData(),"wt")) {
                        Exchange.legacy(export,out);
                    }
                    done("Lab用に保存しました。履歴は含みません。");
                }
            } catch(Exception e) {
                done(code==12?"Lab v2の形式と元の見本を確認してください。削除、変更、重複は取り込めません。":code==10?"PC版の履歴付きJSONを確認してください。手元は変更していません。":
                    "保存できませんでした。保存先に未完成のファイルが残る場合があります。");
            }
        }).start();
    }
    private void done(String message) {
        runOnUiThread(()->{
            if(isDestroyed() || isFinishing()) return;
            controls(false); notice(message);
        });
    }
    private Button run;
    private TextView result;
    private Thread worker;

    private TextView line(LinearLayout box,String value,int size) {
        TextView view=new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(Color.rgb(24,54,70));
        view.setPadding(0,16,0,16);
        box.addView(view);
        return view;
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll=new ScrollView(this);
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        int pad=(int)(22*getResources().getDisplayMetrics().density);
        scroll.setOnApplyWindowInsetsListener((v,insets)->{
            v.setPadding(pad,pad+insets.getSystemWindowInsetTop(),pad,pad+insets.getSystemWindowInsetBottom());
            return insets;
        });
        scroll.addView(box);
        line(box,"Digloq 0.4  /  英数字の見本",23);
        line(box,Build.MANUFACTURER+" "+Build.MODEL+"   Android "+Build.VERSION.RELEASE+
            "   "+(android.os.Process.is64Bit()?"64":"32")+" bit",14);
        line(box,"PCの見本を開き、Labで追加した見本を履歴付きでPCへ戻せます。終了すると見本は消えます。",15);
        status=line(box,"見本なし",17);
        status.setSaveEnabled(false);
        open=new Button(this);
        open.setText("履歴付き見本を開く");
        open.setOnClickListener(v->choose(null));
        box.addView(open);
        save=new Button(this);
        save.setText("Lab用に保存（履歴なし）");
        save.setOnClickListener(v->choose(active));
        box.addView(save);
        attach=new Button(this);
        attach.setText("Labの追加分を確認してPCへ戻す");
        attach.setOnClickListener(v->chooseFile(12,null,null));
        box.addView(attach);
        clear=new Button(this);
        clear.setText("メモリから見本を外す");
        clear.setOnClickListener(v->{ active=null; status.setText("見本なし"); controls(false); });
        box.addView(clear);
        line(box,"負荷試験  /  付属データのみ",19);
        run=new Button(this);
        run.setText("計測を始める");
        run.setBackgroundColor(Color.rgb(0,111,108));
        run.setTextColor(Color.WHITE);
        box.addView(run,LinearLayout.LayoutParams.MATCH_PARENT,LinearLayout.LayoutParams.WRAP_CONTENT);
        result=line(box,"見本496件で、履歴の有無による違いを比較します。",17);
        result.setSaveEnabled(false);
        line(box,"各条件で予備5回、計測31回。時間はJSON解析・検証・復号（後半は差分判定も含む）の中央値と95パーセンタイルです。割当量はプロセス全体の累積割当の増分から求めた1回平均で、最大メモリ使用量ではありません。",14);
        controls(false);
        run.setOnClickListener(v->{
            controls(true);
            result.setText("計測中…");
            worker=new Thread(this::measure);
            worker.start();
        });
        setContentView(scroll);
    }
    private long allocated() {
        try { return Long.parseLong(Debug.getRuntimeStat("art.gc.bytes-allocated")); }
        catch(RuntimeException e) { return -1; }
    }
    private byte[] load(String name) throws Exception {
        byte[] raw;
        try(InputStream in=getAssets().open(name+".json");
            ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] buf=new byte[8192];
            int n;
            while((n=in.read(buf))!=-1) out.write(buf,0,n);
            raw=out.toByteArray();
        }
        return raw;
    }
    private void process(byte[] raw, Probe local, int count, int depth) throws Exception {
        if(local==null) {
            Probe.read(raw,count,depth);
            return;
        }
        Probe.Plan p=local.compare(Probe.parse(raw),false);
        Probe.check(p.added==1 && p.removed==0 &&
                    p.action.equals(depth==100 ? "replace" : "copy_history"));
    }
    private String trial(int count,int depth,Probe local) throws Exception {
        byte[] raw=load(local==null ? count+"-"+depth : (depth==100 ? "full" : "short"));
        long[] times=new long[31];
        for(int i=0;i<5;i++) process(raw,local,count,depth);
        long before=allocated();
        for(int i=0;i<times.length;i++) {
            if(Thread.interrupted()) throw new InterruptedException();
            long t=System.nanoTime();
            process(raw,local,count,depth);
            times[i]=System.nanoTime()-t;
        }
        long after=allocated();
        Arrays.sort(times);
        String bytes=before<0 || after<=before ? "取得不可" :
            String.format(Locale.JAPAN,"%.1f KiB",(after-before)/31.0/1024);
        return String.format(Locale.JAPAN,"見本%d件  /  履歴%d件\n%,d B   中央値 %.3f ms\nP95 %.3f ms   平均割当 %s\n\n",
            count,depth,raw.length,times[15]/1e6,times[29]/1e6,bytes);
    }
    private void measure() {
        try {
            int tests=Probe.verify(this::load);
            Probe local=Probe.parse(load("local"));
            String report="PC版との判定一致  "+tests+" / 8件\n\n① 読み込みのみ\n"
                +trial(8,0,null)+trial(496,0,null)+trial(496,100,null)
                +"② 読み込み＋差分判定\n手元495件、受信のみ1件、手元のみ0件\n\n"
                +"履歴不足 → 別用途に複製\n"+trial(496,1,local)
                +"共通の第1版を確認 → 置換候補\n"+trial(496,100,local);
            finishReport(report);
        } catch(InterruptedException e) { return; }
          catch(Exception e) { finishReport("試験データの検証に失敗しました。 "+e.getClass().getSimpleName()); }
    }
    private void finishReport(String text) {
        runOnUiThread(()->{
            if(isDestroyed() || isFinishing()) return;
            result.setText(text);
            controls(false);
            run.setText("もう一度計測");
        });
    }
    @Override protected void onDestroy() {
        if(worker!=null) worker.interrupt();
        super.onDestroy();
    }
}
