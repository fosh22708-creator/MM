# مود منيو + ESP للعبة Unity IL2CPP (Morpeh ECS)

تم التحليل من `dump.cs` الحقيقي (48MB). التفاصيل الكاملة: [ANALYSIS_AR.md](ANALYSIS_AR.md)

**اللي يشتغل بالنسخة الأولى:**
- كشف كل اللاعبين/الشخصيات (PedViewProvider) + صندوق حولهم + شريط دم + درع + آيدي رقمي + مسافة + خطوط Snap (اختياري)
- تمييز لوني: **أحمر** = لاعب، **رمادي** = NPC (`PedNPC`)، **سماوي** = أنت، **غامق** = ميت (`PedViewDead`)
- قائمة MOD عائمة بسويتشات لكل شيء + لوج تشخيص حي داخل القائمة (أهم أداة لتصليح الأخطاء!)

## الهيكل
```
input/dump.cs            <- ملفك الأصلي (مُستثنى من Git، لا ينرفع)
scripts/parse_dump.py    <- محلّل عام (للمرجع، اللعبة ECS فتحليله ناقص)
scripts/build_lib.sh     <- بناء libmod.so بالـ NDK
mod/jni/                 <- كود Native (,resolver il2cpp + ESP + JNI)
mod/java/com/modmenu/    <- القائمة والرسم + ModInitProvider (تحميل تلقائي)
library/                 <- المكتبة الجاهزة للدمج (libmod.so + dex بعد البناء)
scripts/build_library.sh <- يبني المكتبة كاملة
scripts/merge_into_game.sh <- يدمج المكتبة بأي APK لعبة بأمر واحد
output/                  <- مخرجات المحلّل
```

## البناء (مرة وحدة)
تحتاج: **Android NDK** (من Android Studio > SDK Manager > NDK، أو نزّله مباشرة) + **JDK** + أدوات APK:
`apktool` و `zipalign`/`apksigner` (تيجي مع Android SDK build-tools).

### 1) ابنِ المكتبة
```bash
cd unity_il2cpp_esp_mod
NDK=/مسار/android-ndk ./scripts/build_lib.sh
# الناتج: mod/libs/arm64-v8a/libmod.so  (+ armeabi-v7a إن كانت اللعبة تدعمها)
```
> ملاحظة بيئتي: أنا ما عندي NDK هنا، فالتجميع تم كـ syntax-check فقط (`g++ -fsyntax-only` نظيف).
> الـ `.so` النهائي ينبني عندك بهالخطوة.

### 2) ابنِ الـ dex للجافا
الملفات الأربعة بـ `mod/java/com/modmenu/` تحتاج تتحوّل لـ `.dex`:
بأسهل طريقة: أنشئ مشروع Android فارغ بـ Android Studio، انسخ الحزمة `com.modmenu` داخله،
وابنِ APK — ثم خذ `classes.dex` الناتج (أو أي dex يحتوي حزمتنا) وسمّه `classes2.dex`.

بدون Android Studio (سطر أوامر):
```bash
javac -source 8 -target 8 -cp $ANDROID_JAR -d out $(find mod/java -name "*.java")
$SDK/build-tools/*/d8 --output . out/com/modmenu/*.class
mv classes.dex classes2.dex
```

### 3) ركّب كل شيء داخل الـ APK الأصلي
```bash
apktool d game.apk -o work
# المكتبة (حسب ABI اللعبة الفعلي داخل work/lib/)
cp mod/libs/arm64-v8a/libmod.so work/lib/arm64-v8a/
cp classes2.dex work/
```
### 4) باتش نشاط البداية (smali)
افتح `work/smali/com/unity3d/player/UnityPlayerActivity.smali`،
داخل دالة `onCreate(Landroid/os/Bundle;)V` وقبل `return-void` الأخير أضف:
```smali
invoke-static {p0}, Lcom/modmenu/ModLoader;->init(Landroid/app/Activity;)V
```
> إن لم يوجد UnityPlayerActivity بالمسار نفسه، ابحث: `grep -rl "UnityPlayerActivity" work/smali`
> واسترشد بالـ Activity المعرّف بـ `android.intent.action.MAIN` في `work/AndroidManifest.xml`.

### 5) أعد البناء ووقّع
```bash
apktool b work -o game_mod.apk
$SDK/build-tools/*/zipalign -v 4 game_mod.apk game_mod_aligned.apk
$SDK/build-tools/*/apksigner sign --ks mykey.jks game_mod_aligned.apk
# أول مرة أنشئ مفتاح: keytool -genkey -v -keystore mykey.jks -alias mod -keyalg RSA -keysize 2048 -validity 10000
```
احذف اللعبة الأصلية أولاً (التوقيع مختلف) ثم ثبّت المعدّلة.

## التشخيص (عند أي مشكلة)
افتح قائمة MOD واقرأ قسم **LOG** — يعرض:
- هل اتصل بـ il2cpp؟ هل وُجد PedViewProvider؟ أوفسيتاته؟ هل وُجد World.Default والـ Stashes؟
- `players: N` = عدد اللاعبين المرسومين الآن.

أخطاء متوقعة وحلولها في اللوج/التقرير: شوف `ANALYSIS_AR.md` (قسم "ما لم نتحقق منه").

## الطريقة السهلة: مكتبة جاهزة (Drop-in Library) ⭐
حوّلنا المود إلى مكتبة تُدمج بأي APK لعبة بأمر واحد — بدون باتش Smali:

```bash
# 1) ابنِ المكتبة مرة وحدة (libmod.so + classes2.dex داخل library/)
NDK=/path/ndk ANDROID_JAR=/path/android.jar D8=/path/d8 ./scripts/build_library.sh

# 2) ادمجها باللعبة (فك/نسخ/باتش Manifest/بناء/توقيع تلقائياً)
./scripts/merge_into_game.sh game.apk game_mod.apk
```

آلية الدمج: الـdex يحتوي `ModInitProvider` (ContentProvider بالـManifest) —
يُحمّل المكتبة ويسجّل مراقب دورة حياة، وعند ظهور `UnityPlayerActivity` يحقن
القائمة والـESP تلقائياً. التفاصيل: [library/README_LIB_AR.md](library/README_LIB_AR.md)

الطريقة البديلة القديمة (باتش Smali يدوي) ما زالت موثقة بالأسفل وتعمل بـ `METHOD=smali`.

## تحذيرات صريحة
- لعبة **أونلاين**: مود ESP قد يخالف شروط الخدمة وقد يُحظر حسابك — الاستخدام على مسؤوليتك.
- توقيع APK المختلف = لازم حذف الأصلية. بعض الألعاب تفحص التوقيع/الملفات (integrity) فتكرش عند الفتح — عندها نحتاج bypass منفصل (ما زال ممكناً بالـdump نفسه).
- `dump.cs` (48MB) محلي فقط ومُستثنى من Git.
