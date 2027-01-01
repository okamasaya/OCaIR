package org.digloq.history;

import android.app.Activity;
import android.os.*;
import android.widget.*;
import android.graphics.Color;
import java.io.*;
import java.util.Arrays;
import java.util.Locale;

public final class MainActivity extends Activity {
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
        line(box,"Digloq  /  履歴の負荷試験",23);
        line(box,Build.MANUFACTURER+" "+Build.MODEL+"   Android "+Build.VERSION.RELEASE+
            "   "+(android.os.Process.is64Bit()?"64":"32")+" bit",14);
        line(box,"付属の英数字見本を読み込みます。\n個人データの使用・通信・保存はありません。",15);
        run=new Button(this);
        run.setText("計測を始める");
        run.setBackgroundColor(Color.rgb(0,111,108));
        run.setTextColor(Color.WHITE);
        box.addView(run,LinearLayout.LayoutParams.MATCH_PARENT,LinearLayout.LayoutParams.WRAP_CONTENT);
        result=line(box,"見本496件で、履歴の有無による違いを比較します。",17);
        result.setSaveEnabled(false);
        line(box,"各条件で予備5回、計測31回。時間はJSON解析・検証・復号の中央値と95パーセンタイルです。割当量はプロセス全体の累積割当の増分から求めた1回平均で、最大メモリ使用量ではありません。",14);
        run.setOnClickListener(v->{
            run.setEnabled(false);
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
    private String trial(int count,int depth) throws Exception {
        byte[] raw;
        try(InputStream in=getAssets().open(count+"-"+depth+".json");
            ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] buf=new byte[8192];
            int n;
            while((n=in.read(buf))!=-1) out.write(buf,0,n);
            raw=out.toByteArray();
        }
        long[] times=new long[31];
        for(int i=0;i<5;i++) Probe.read(raw,count,depth);
        long before=allocated();
        for(int i=0;i<times.length;i++) {
            if(Thread.interrupted()) throw new InterruptedException();
            long t=System.nanoTime();
            Probe.read(raw,count,depth);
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
            String report=trial(8,0)+trial(496,0)+trial(496,100);
            finishReport(report);
        } catch(InterruptedException e) { return; }
          catch(Exception e) { finishReport("試験データの検証に失敗しました。 "+e.getClass().getSimpleName()); }
    }
    private void finishReport(String text) {
        runOnUiThread(()->{
            if(isDestroyed() || isFinishing()) return;
            result.setText(text);
            run.setEnabled(true);
            run.setText("もう一度計測");
        });
    }
    @Override protected void onDestroy() {
        if(worker!=null) worker.interrupt();
        super.onDestroy();
    }
}
