# 保留供 WebView 调用的 @JavascriptInterface 桥接方法
-keepattributes *Annotation*
-keepclassmembers class cn.gxd99999.vamos.** {
    @android.webkit.JavascriptInterface <methods>;
}
