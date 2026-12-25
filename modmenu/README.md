# Mirage City — Mod Menu (Android ARM64)

مشروع native Mod Menu للعبة **Gangstar Mirage City: Online / Mirage City** المبنية على Unreal Engine، بواجهة ImGui وهوك رسم OpenGL ES. الربط الأساسي يكون بـ `DT_NEEDED` داخل `libUE4.so`، مو بـ smali.

> ⚠️ **تحذيرات قبل أي تجربة:**
> - اللعبة أونلاين، والفلوس/الألماس/المشتريات محمية سيرفر-سايد؛ تعديلات الذاكرة ما راح تثبتها.
> - خطر حظر الحساب أو الجهاز حقيقي. استخدم **حساب ثانوي فقط**، ولا تستخدم حسابك الأساسي.
> - الأوفسيتات خاصة بنسخة `libUE4.so` بالضبط؛ أي تحديث للعبة يتطلب استخراج جديد.
> - الكود بُني بنجاح، لكن لم يُختبر على جهاز اللعبة. احتفظ دائماً بالـ APK والأصول الأصلية.

## الملفات

- `jni/Main.cpp` — constructor و`JNI_OnLoad`، هوك `eglSwapBuffers`، وتثبيت ImGui.
- `jni/Menu.cpp` / `Menu.h` — قائمة المنيو وإعداداتها.
- `jni/ESP.cpp` / `ESP.h` — كود ESP: صندوق + اسم + مسافة، مع استثناء اللاعب المحلي.
- `jni/Offsets.h` — أوفسيتات مستخرجة من نسخة `libUE4.so` المرفقة.
- `jni/Hook.h` — inline hook لARM64.
- `jni/imgui/` — Dear ImGui وOpenGL ES backend.
- `tools/extract_offsets.py` — مستخرج الأوفسيتات من ELF (APS2 + أسماء مشفرة XOR-0x5C).
- `link_to_ue4.py` — إضافة `libmodmenu.so` كـ `DT_NEEDED` عبر LIEF.
- `build.sh` — بناء `libmodmenu.so` بـ Android NDK.

## 1) البناء

تحتاج Android NDK (يُفضّل r26 أو أحدث) وGNU Make:

```bash
cd modmenu
ANDROID_NDK_HOME=/path/to/android-ndk-r26d bash build.sh
```

الناتج:

```text
modmenu/out/libmodmenu.so
```

البناء استخدم `arm64-v8a` وC++17 و16KB page alignment. إذا اللعبة تستخدم Vulkan بدلاً من OpenGL ES، الرسم الحالي ما راح يظهر؛ يلزم backend رسم مختلف.

## 2) مراجعة الأوفسيتات

المستخرج بديل عن العمل اليدوي، و**IDA Pro يبقى خطوة التحقق الموصى بها**:

```bash
python3 modmenu/tools/extract_offsets.py /path/to/libUE4.so
```

قارن الناتج مع `jni/Offsets.h` وحدّثه إذا اختلفت نسخة اللعبة. ميزات God Mode/السرعة/الذخيرة ما زالت تحتاج أوفسيتات ودوال خاصة؛ لا تعتبرها جاهزة لمجرد وجود أزرارها.

## 3) الربط بـ `libUE4.so`

ثبّت LIEF أولاً:

```bash
python3 -m pip install lief
```

لربط ملف مكتبة مباشرة (يسوي نسخة `.bak`):

```bash
python3 modmenu/link_to_ue4.py \
  --ue4 /path/to/libUE4.so \
  --so modmenu/out/libmodmenu.so
```

أو داخل مجلد مفكوك بـ apktool، مع نسخ المكتبة للمسار الصحيح:

```bash
python3 modmenu/link_to_ue4.py \
  --decoded /path/to/decoded \
  --so modmenu/out/libmodmenu.so
```

النتيجة المطلوبة:

```text
lib/arm64-v8a/libUE4.so       # فيه DT_NEEDED: libmodmenu.so
lib/arm64-v8a/libmodmenu.so   # المكتبة المبنية
```

constructor موجود في `libmodmenu.so` لأن `DT_NEEDED` لا يستدعي `JNI_OnLoad` بالضرورة.

## 4) إكمال الـ APK

الحزمة الجاهزة في مساحة العمل:

```text
google_drive/modmenu-libs.zip
```

تحتوي الملفين أعلاه بالمسارات الصحيحة. لإنتاج APK قابل للتثبيت يلزم **الـ APK الرسمي الأصلي**؛ نستبدل بهاتين المكتبتين ثم نعيد `zipalign` و`apksigner` (أو apktool build + signing). بدون APK الأصلي لا يمكن إنشاء ملف تثبيت كامل.

## فحص سريع

```bash
python3 modmenu/link_to_ue4.py --check /path/to/libUE4.so
readelf -d /path/to/libUE4.so | grep libmodmenu
```

للوج على الجهاز:

```bash
adb logcat -s ModMenu
```

ابحث عن `ModMenu تحمّل` و`libUE4.so base` و`ImGui جاهز`.
