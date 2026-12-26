# مكتبة المود الجاهزة للدمج (Library)

هذا المجلد هو **منتج المكتبة النهائي** — كل ما تحتاجه لدمج المود بأي نسخة من اللعبة:

```
library/
├── arm64-v8a/libmod.so      <- تتوّلد بالبناء
├── armeabi-v7a/libmod.so    <- تتوّلد بالبناء (إن دعمها NDK)
├── classes2.dex             <- تتوّلد بالبناء
├── MANIFEST.json / SHA256SUMS
└── README_LIB_AR.md
```

## ابنِ المكتبة (مرة وحدة)
```bash
cd unity_il2cpp_esp_mod
NDK=/path/to/android-ndk \
ANDROID_JAR=/path/to/platforms/android-34/android.jar \
D8=/path/to/build-tools/34.0.0/d8 \
  ./scripts/build_library.sh
```

## ادمجها باللعبة (أمر واحد)
```bash
./scripts/merge_into_game.sh /path/to/game.apk ./game_mod.apk
```
السكربت يسوي كل شيء تلقائياً: فك الـAPK ← نسخ الـ`.so` للـABI الموجود فعلاً باللعبة ←
نسخ الـdex برقم جديد ← إضافة Provider بالـManifest ← إعادة بناء ← محاذاة ← توقيع.

## طريقة العمل (بدون باتش Smali)
1. الـAPK فيه `ModInitProvider` (ContentProvider) — يشتغل قبل أول شاشة.
2. عند فتح `UnityPlayerActivity` يُحقن زر **MOD** وطبقة الـESP فوق نافذة اللعبة.
3. الـnative ينتظر `libil2cpp.so` ثم يحلّ كلاسات اللعبة بالاسم (PedViewProvider وغيرها).

طريقة بديلة (Smali): `METHOD=smali ./scripts/merge_into_game.sh ...`

> ⚠️ بما أن التوقيع يتغير، احذف اللعبة الأصلية قبل تثبيت المعدّلة.
> ⚠️ الملفات الثنائية (`*.so`/`*.dex`) لا تُرفع للـGit — تُبنى محلياً بهالخطوات.
