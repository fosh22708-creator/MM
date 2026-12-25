# Mirage City — Mod Menu (Android ARM64)

مشروع native Mod Menu للعبة **Gangstar Mirage City: Online / Mirage City** المبنية على Unreal Engine، بواجهة ImGui وهوك رسم OpenGL ES. الربط الأساسي يكون بـ `DT_NEEDED` داخل `libUE4.so`، مو بـ smali.

> ⚠️ **تحذيرات قبل أي تجربة:**
> - اللعبة أونلاين، والفلوس/الألماس/المشتريات محمية سيرفر-سايد؛ تعديلات الذاكرة ما راح تثبتها.
> - خطر حظر الحساب أو الجهاز حقيقي. استخدم **حساب ثانوي فقط**، ولا تستخدم حسابك الأساسي.
> - الأوفسيتات خاصة بنسخة `libUE4.so` بالضبط؛ أي تحديث للعبة يتطلب استخراج جديد.
> - الكود بُني بنجاح، لكن لم يُختبر على جهاز اللعبة. احتفظ دائماً بالـ APK والأصول الأصلية.
- بعض الألعاب تتحقق من توقيعها الأصلي عند الإقلاع وترفض النسخة المعدّلة.

## الملفات

- `jni/Main.cpp` — constructor و`JNI_OnLoad`، هوك `eglSwapBuffers`، وتثبيت ImGui.
- `jni/Menu.cpp` / `Menu.h` — قائمة المنيو وإعداداتها.
- `jni/ESP.cpp` / `ESP.h` — كود ESP: صندوق + اسم + مسافة، مع استثناء اللاعب المحلي.
- `jni/Offsets.h` — أوفسيتات مستخرجة من نسخة `libUE4.so` المرفقة.
- `jni/Hook.h` — inline hook لARM64.
- `jni/imgui/` — Dear ImGui وOpenGL ES backend.
- `tools/extract_offsets.py` — مستخرج الأوفسيتات من ELF (APS2 + أسماء مشفرة XOR-0x5C).
- `link_to_ue4.py` — إضافة `libmodmenu.so` كـ `DT_NEEDED` عبر LIEF.
- `build.sh` — بناء `libmodmenu.so` (NDK، أو zig بدون NDK تلقائياً).
- `merge_apk.py` — دمج كامل: استخراج `libUE4.so` + حقن المكتبة + ربط `DT_NEEDED` + توقيع v2+v3.
- `tools/apk_sign.py` — موقّع APK v2+v3 بدون Java (شهادة debug ذاتية).

## 1) البناء

### أ) بـ Android NDK (الطريقة الرسمية)

تحتاج Android NDK (يُفضّل r26 أو أحدث) وGNU Make:

```bash
cd modmenu
ANDROID_NDK_HOME=/path/to/android-ndk-r26d bash build.sh
```

### ب) بـ zig بدون NDK (طريقة بديلة)

إذا ما عندك NDK، `build.sh` يرجع تلقائياً للبناء بـ zig:

```bash
pip install ziglang   # مرة وحدة
cd modmenu
bash build.sh         # يبني بـ zig c++ -target aarch64-linux-musl
```

البناء يستخدم الهيدرات الموجودة في `sysroot_include/` (هيدرات `jni.h` و`android/log.h` و`GLES3`/`EGL`/`KHR`). zig يربط ضد musl بدل bionic، لكن الرموز الخارجية (JNI/EGL/OpenGL ES/log) تُحل وقت التشغيل داخل عملية اللعبة، فهذا مقبول لمكتبة `DT_NEEDED`.

الناتج (من أي طريقة):

```text
modmenu/out/libmodmenu.so
```

البناء يستخدم `arm64-v8a` وC++17 و16KB page alignment. إذا اللعبة تستخدم Vulkan بدلاً من OpenGL ES، الرسم الحالي ما راح يظهر؛ يلزم backend رسم مختلف.

## 2) مراجعة الأوفسيتات

### المستخرج الشامل (الجديد) — dump_everything.py

يستخرج من `libUE4.so` كل شي ممكن بملف txt واحد:

```bash
python3 modmenu/tools/dump_everything.py /path/to/libUE4.so out.txt
```

يطلع: 81,546 اسم مفكوك، 105,383 خاصية بأوفسيتاتها، 121 دالة UE4 قياسية
بعناوين native ومعاملاتها، 86 دالة SAFL مخصصة للعبة، وكل رموز dynsym.

**النتائج المستخرجة من libUE4.so الحقيقية (نسخة 196MB — محفوظة بـ `libUE4_dump.txt`):**

| الخاصية | الأوفسيت | المكان |
|---|---|---|
| Health / MaxHealth | 0x38 / 0x34 | StatsComponent |
| MaxWalkSpeed | 0x19c | CharacterMovementComponent |
| WalkSpeed/RunSpeed/SprintSpeed | 0x1890-0x1898 | Pawn/Character |
| VehicleSpeed | 0x25c | Vehicle |
| CurrentAmmo | 0x390 | BatteryWeapon |
| GWorld slot | 0xbb17e30 | (مؤكّد) |

**دوال اللعبة المخصصة SAFL_* بعناوينها الحقيقية:**

```text
SAFL_Health_SetInvulnerable = 0x6b4d170   ← God Mode
SAFL_Health_IsAlive         = 0x6b48ef8
SAFL_Wanted_SetLevel        = 0x6b4f23c   ← مستوى المطلوبية
SAFL_Wanted_IgnorePlayer    = 0x6b480e0   ← الشرطة تتجاهلك
SAFL_Car_Speed              = 0x6b46d18
SAFL_Weapon_SetDamage       = 0x6a6c5a0   ← ضرر السلاح
Func_K2_GetActorLocation    = 0x717f8ec
Func_GetHealth              = 0x66b61a0
```

البنية المؤكدة لسجل UFunction (أثبتناها بفحص ثنائي):

```text
سجل UFunction = slot الاسم - 0x18
  +0x48: FunctionFlags (uint32)
  +0x50: معاملات الدالة (اسم كل معامل)
  +0x78: Func (FNativeFuncPtr) — مؤشر الكود الحقيقي
```

المستخرج القديم (الأوفسيتات الأساسية للـ ESP) موجود أيضاً:

```bash
python3 modmenu/tools/extract_offsets.py /path/to/libUE4.so
```

قارن الناتج مع `jni/Offsets.h` وحدّثه إذا اختلفت نسخة اللعبة.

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

## 4) دمج كل شيء بأمر واحد (بدون Java ولا apktool)

`merge_apk.py` يسوي كل خطوات الدمج والاستخراج والتوقيع بأمر واحد:

```bash
python3 modmenu/merge_apk.py --apk MirageCity.apk
```

وش يسوي بالضبط:

1. يفك الـ APK الأصلي (zip عادي — بدون apktool).
2. يستخرج `lib/arm64-v8a/libUE4.so` ويحفظها بجانب الناتج.
3. يشيل التوقيع القديم (`META-INF/*`).
4. ينسخ `libmodmenu.so` داخل `lib/arm64-v8a/`.
5. يضيف `libmodmenu.so` كـ `DT_NEEDED` داخل `libUE4.so` (عبر LIEF) —
   فيتحمّل تلقائياً مع اللعبة **بدون أي باتش smali**.
6. يعيد ترتيب الـ zip: مكتبات `.so` بدون ضغط وبمحاذاة 16KB (متطلبات Android 15+).
7. يوقّع الناتج بـ APK Signature Scheme **v2+v3** (شهادة debug ذاتية)
   ويتحقق من التوقيع فوراً.

الناتج:

```text
MirageCity-modmenu.apk      # جاهز للتثبيت
libUE4.so                   # المكتبة المستخرجة (ومربوطة بـ DT_NEEDED)
MirageCity-modmenu.apk.cert.pem  # شهادة التوقيع (احتفظ بها)
```

خيارات إضافية:

```bash
python3 modmenu/merge_apk.py --apk game.apk \
  --so modmenu/out/libmodmenu.so \      # مسار المكتبة المبنية
  --out game-modmenu.apk \              # اسم الناتج
  --no-link                             # لا تعدّل libUE4.so
```

متطلبات بايثون:

```bash
pip install lief cryptography apksigtool
```

> ⚠️ ملاحظة مهمة: بعض الألعاب تتحقق من توقيعها الأصلي عند الإقلاع (signature
> check / Play Integrity) وترفض النسخة المعدّلة. اللعبة أونلاين فالحماية
> سيرفر-سايد جزئياً. استخدم حساب ثانوي دائماً.

### الطريقة البديلة (apktool + smali)

إذا تبي باتش يدوي داخل smali:

```bash
apktool d MirageCity.apk -o decoded
python3 modmenu/inject.py --decoded decoded --so modmenu/out/libmodmenu.so
# بعدها حمّل المكتبة بـ loadLibrary داخل GameActivity.smali (شوف README)
apktool b decoded -o modded.apk
zipalign -p -f 4 modded.apk modded-aligned.apk
apksigner sign --ks debug.keystore modded-aligned.apk
```

## 5) استخراج المكتبة لحالها

إذا تبي `libUE4.so` فقط بدون دمج:

```bash
python3 modmenu/merge_apk.py --apk MirageCity.apk --no-link --no-sign --out /tmp/x.apk
# الناتج libUE4.so بجانب /tmp/x.apk — أو استخرجها يدوياً:
unzip -j MirageCity.apk lib/arm64-v8a/libUE4.so -d .
```

بعدها استخرج الأوفسيتات:

```bash
python3 modmenu/tools/extract_offsets.py libUE4.so
```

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
