package jp.kinoko.peer;
import android.app.Activity;
import android.location.*;
import android.os.*;
import android.view.WindowManager;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
// A separate uid, visible for just the overlap. No network, no coordinate reads.
public final class Peer extends Activity implements LocationListener {
    private int count;
    private LocationManager manager;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        if (!(Build.HARDWARE.startsWith("ranchu") || Build.MODEL.contains("sdk")) || Build.VERSION.SDK_INT != 37) {finish();return;}
        if(checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION)!=0)return;
        manager=getSystemService(LocationManager.class);
        manager.requestLocationUpdates("gps",1000,0,this);
    }
    @Override public void onLocationChanged(Location f){
        if(!Build.HARDWARE.startsWith("ranchu") || !"gps".equals(f.getProvider()))return;
        try(FileOutputStream s=openFileOutput("count",MODE_PRIVATE)){
            s.write(Integer.toString(++count).getBytes(StandardCharsets.US_ASCII));
        }catch(Exception e){finish();}
    }
    @Override protected void onStop(){
        if(manager!=null)manager.removeUpdates(this);
        super.onStop();
        finish();
    }
}
