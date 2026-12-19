import glob, re
# 1) permissions
p = "android/app/src/main/AndroidManifest.xml"
m = open(p, encoding="utf-8").read()
perms = (
    '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />\n'
    '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n'
    '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n'
)
if "FOREGROUND_SERVICE_MEDIA_PLAYBACK" not in m:
    m = m.replace("<application", perms + "    <application", 1)
open(p, "w", encoding="utf-8").write(m)

# 2) MainActivity: back button minimises (like Spotify); earbuds out -> pause
mp = glob.glob("android/app/src/main/java/**/MainActivity.java", recursive=True)[0]
pkg = re.search(r"package\s+([\w.]+);", open(mp, encoding="utf-8").read()).group(1)
open(mp, "w", encoding="utf-8").write("""package %s;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.media.AudioManager;
import android.os.Bundle;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    private final BroadcastReceiver noisy = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            if (AudioManager.ACTION_AUDIO_BECOMING_NOISY.equals(i.getAction()) && getBridge() != null) {
                WebView w = getBridge().getWebView();
                w.evaluateJavascript("window.__emberPause&&window.__emberPause()", null);
            }
        }
    };

    @Override
    public void onCreate(Bundle b) {
        super.onCreate(b);
        registerReceiver(noisy, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY));
    }

    @Override
    public void onDestroy() {
        try { unregisterReceiver(noisy); } catch (Exception e) { }
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (getBridge() == null) { moveTaskToBack(true); return; }
        getBridge().getWebView().evaluateJavascript(
            "window.__emberBack?window.__emberBack():false",
            v -> { if (!"true".equals(v)) moveTaskToBack(true); });
    }
}
""" % pkg)

# 3) small + fast release build
g = "android/app/build.gradle"
s = open(g, encoding="utf-8").read()
if "checkReleaseBuilds" not in s:
    s = s.replace("android {", "android {\n    lint {\n        checkReleaseBuilds false\n        abortOnError false\n    }", 1)
s = s.replace("minifyEnabled false", "minifyEnabled true\n            shrinkResources true\n            signingConfig signingConfigs.debug", 1)
open(g, "w", encoding="utf-8").write(s)
open("android/app/proguard-rules.pro", "a").write("""
-keepattributes *Annotation*,Signature,InnerClasses
-keep class com.getcapacitor.** { *; }
-keep class ar.com.anura.** { *; }
-keep class io.github.jofr.** { *; }
-keep class com.capacitorjs.** { *; }
-keep class %s.** { *; }
""" % pkg)
print("patched", pkg)
