package org.ocair.studio.preview;

import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.*;

public final class ShotProvider extends ContentProvider {
    static final Uri URI = Uri.parse("content://org.ocair.studio.preview.shot/capture.jpg");
    static File file(Context c) { return new File(c.getCacheDir(),"capture.jpg"); }
    public boolean onCreate(){return true;}
    public String getType(Uri u){return "image/jpeg";}
    public ParcelFileDescriptor openFile(Uri u,String mode) throws FileNotFoundException {
        if(!URI.equals(u)) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(file(getContext()),ParcelFileDescriptor.parseMode(mode));
    }
    public Cursor query(Uri u,String[] cols,String s,String[] a,String o){
        if(!URI.equals(u)) return null;
        if(cols==null) cols=new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
        MatrixCursor c=new MatrixCursor(cols);
        MatrixCursor.RowBuilder row=c.newRow();
        for(String col:cols){
            if(OpenableColumns.DISPLAY_NAME.equals(col)) row.add("capture.jpg");
            else if(OpenableColumns.SIZE.equals(col)) row.add(file(getContext()).length());
            else row.add(null);
        }
        return c;
    }
    public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    public int update(Uri u,ContentValues v,String s,String[] a){return 0;}
    public int delete(Uri u,String s,String[] a){return 0;}
}
