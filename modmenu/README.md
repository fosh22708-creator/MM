# 🎮 Mirage City — Mod Menu (Gangstar Mirage City / Unreal Engine)

قالب مشروع Mod Menu لأندرويد (ARM64) للعبة **Gangstar Mirage City** المبنية على Unreal Engine:

- `jni/Main.cpp` — نقطة الدخول: يبدي من **constructor** (إذا المكتبة مربوطة بـ `libUE4.so`) أو من `JNI_OnLoad`، ويثبّت هوك `eglSwapBuffers` حتى يرسم قائمة ImGui فوق اللعبة.
- `jni/Menu.cpp` — واجهة القائمة بأقسام: Player / Weapon / Vehicle / Visuals / Settings (مع زر MOD صغير للفتح والإغلاق).
- `jni/ESP.cpp` — دوال كشف ESP (صناديق + أسماء + مسافة حوال اللاعبين) — شرحها تحت.
- `jni/Hook.h` — هوك ARM64 مدمج (absolute-jump trampoline) بدون مكتبات خارجية.
- `jni/imgui/` — مكتبة Dear ImGui (رسم القائمة فوق اللعبة).
- `jni/Offsets.h` — **هنا تعبّي أرقام الأوفسيتات** المستخرجة بـ IDA Pro من `libUE4.so` مالت نسختك.
- `link_to_ue4.py` — يربط المنيو بمكتبة اللعبة (يضيف `libmodmenu.so` كـ DT_NEEDED داخل `libUE4.so`).
- `build.sh` — يبني `libmodmenu.so` بواسطة ndk-build.
- `inject.py` — (بديل) ينسخ المكتبة داخل نسخة مفكوكة بـ apktool للطريقة اليدوية عبر smali.

> ⚠️ **تنبيهات مهمة (اقرأها أول):**
> - اللعبة أونلاين وحسابها محمي من السيرفر: الفلوس/الألماس/فتح السيارات **ما راح تشتغل أبداً** مهما سويت، لأن السيرفر يتحقق منها.
> - خطر حظر الحساب والجهاز حقيقي. جرّب **بحساب ثانوي فقط**، وجرّب أولاً على تدريب/طور فردي إن وجد.
> - الأوفسيتات مرتبطة برقم نسخة اللعبة بالضبط: أي تحديث للعبة لازم استخراج جديد.
> - احتفظ بنسخة احتياطية من الـ APK الرسمي ومن `libUE4.so` الأصلي قبل أي تعديل (الأداة تسوي `.bak` تلقائياً).

## المتطلبات على الكمبيوتر
- **Android Studio** مع **Android NDK** (من SDK Manager) — أو نزّله مباشرة.
- **Java 17** + أداة **apktool**.
- **apksigner / zipalign** من Android build-tools (أو `uber-apk-signer` كبديل سهل).
- **LIEF** لربط المكتبة: `pip install lief`
- **IDA Pro** لاستخراج الأوفسيتات (القسم التالي).

## ١) البناء
```bash
cd modmenu
bash build.sh
# الناتج: modmenu/out/libmodmenu.so
```

## ٢) استخراج الأوفسيتات بـ IDA Pro

الهدف: تلگي القيم اللي يحتاجها `jni/Offsets.h` من ملف `lib/arm64-v8a/libUE4.so` داخل الـ APK الرسمي. إذا فتحته بـ IDA والسمبولز موجودة (أسماء دوال ظاهرة) فالموضوع أسهل، بس أغلب نسخ الموبايل stripped — فالطريقة المعتمدة هنا هي **الـ name pool**:

### الفكرة الأساسية
UE4 يخزن أسماء كل الكلاسات والدوال والخصائص داخل بنية الأسماء (FName pool)، ونصوص هاي الأسماء موجودة حرفياً داخل الملف. يعني أي اسم (مثل `PersistentLevel` أو `AcknowledgedPawn`) تلگاه بـ Strings، والـ Xref عليه يوديك لجدول تسجيل الكلاس، ومنّه توصل للدالة أو لبنية الخاصية اللي بيها رقم الأوفسيت جاهز.

### التجهيز
- افتح `libUE4.so` بـ IDA (64-bit ARM).
- خلي **ImageBase = 0** (الافتراضي غالباً) حتى العنوان اللي تشوفه = الأوفسيت مباشرة. إذا كان غير صفر: **الأوفسيت = العنوان − الـ base**.

### أ) إيجاد GWorld (أهم أوفسيت)
1. Window ← Strings، ابحث عن: `PersistentLevel` (هذا اسم خاصية داخل UWorld).
2. انقر على النتيجة واضغط **X** (أو Ctrl+X) حتى تشوف الـ xrefs.
3. الـ xrefs توديك لبيانات تسجيل UWorld ولدوال تلمس الـ World. افتح الدوال ودوّر على النمط:
   `ADRP` (عنوان ثابت بـ .bss/.data) ثم `LDR`، وبعدها قراءات متسلسلة (World ← GameInstance ← …) بدون معاملات.
   **العنوان الثابت هذا هو GWorld.**
4. الأوفسيت = العنوان نفسه (إذا الـ base صفر). اكتبه بـ `Offsets::GWorld`.
5. تحقق بصرياً: العنوان لازم يكون بقسم **.bss** أو **.data** (متغير عالمي)، مو داخل .text.

### ب) أوفسيتات الحقول داخل الكلاسات
نفس الفكرة: دوّر اسم الخاصية بالـ Strings (أمثلة: `OwningGameInstance`، `GameState`، `LocalPlayers`، `PlayerController`، `AcknowledgedPawn`، `PlayerCameraManager`، `PlayerArray`، `PawnPrivate`، `PlayerNamePrivate`، `RootComponent`، `RelativeLocation`).
الـ Xref يوديك لدالة تسجيل الكلاس (`Z_Construct_UClass_...`) وبداخلها بنية كل خاصية (FPropertyParams) بيها **رقم الأوفسيت**. انسخ كل رقم لخانته بنفس الاسم بـ `Offsets.h` (الخانات مسماة بنفس أسماء الخصائص).

### ج) GNames (اختياري حالياً)
يحتاجه بس إذا تريد تفلتر الكلاسات بالاسم أو تدور مكوّنات بالاسم لاحقاً.
1. Strings ← ابحث: `ByteProperty` ← Xref ← جدول الأسماء.
2. تتبّع الجدول وصولاً لدالة قراءة الاسم (`FName::GetEntry` / `ToString`) — الـ ADRP داخلها يشيل عنوان GNames.
3. اكتبه بـ `Offsets::GNames`. (ESP الحالي ما يحتاجه، لأننا نمشي على PlayerArray مباشرة.)

### د) أوفسيتات الدوال (اختياري)
إذا تريد تستعمل دالة اللعبة نفسها بدل حساباتنا (مثل `K2_GetActorLocation`):
دوّر الاسم بالـ Strings ← Xref ← جدول التسجيل راح تلگي عنوان الدالة فيه ← **الأوفسيت = عنوان الدالة**. اكتبه بـ `Offsets::Actor_K2_GetActorLocation` (إذا خليته صفراً الكود يستعمل RootComponent افتراضياً).

### هـ) التحقق
- شغّل اللعبة بالمود وفعّل ESP: إذا ما يرسم شيء وعلى الشاشة تنبيه "اضبط GWorld" ← الأوفسيت الأول غلط، ارجع لخطوة (أ).
- إذا الرسومات ثابتة بمكانها أو مقلوبة ← غلط بأوفسيتات الكاميرا (`PCM_CameraCache` / `CacheEntry_POV`). راجع دالة `APlayerCameraManager::GetCameraLocation` ودوّر القراءات من نوع `[X0, #imm]`.

## ٣) ربط المنيو بالمكتبة (الطريقة الأساسية — DT_NEEDED)

أسهل طريقة وما تحتاج باتش smali: نضيف `libmodmenu.so` كمكتبة مطلوبة (DT_NEEDED) داخل `libUE4.so`، فاللينكر يحمّل المنيو تلقائياً كل ما اللعبة تحمّل مكتبتها، وكودنا يبدي بالعمل من الـ constructor:

```bash
apktool d MirageCity.apk -o decoded
python3 link_to_ue4.py --check decoded/lib/arm64-v8a/libUE4.so   # شوف المكتبات الحالية أول
python3 link_to_ue4.py --decoded decoded --so out/libmodmenu.so  # يربط + ينسخ المكتبة
apktool b decoded -o modded.apk
zipalign -p -f 4 modded.apk modded-aligned.apk
apksigner sign --ks debug.keystore modded-aligned.apk
```
(أو `uber-apk-signer` يختصر خطوتي المحاذاة والتوقيع.)
أزل النسخة الرسمية قبل تثبيت المعدّلة (توقيع مختلف)، ولا تسجّل دخول بحسابك الأساسي أبداً.

> ⚠️ أداة LIEF تعيد بناء الترويسات الداخلية للمكتبة. احتفظ بـ `libUE4.so.bak` اللي تسويه الأداة تلقائياً. إذا اللعبة انهارت بعد الربط، جرّب الطريقة البديلة تحت (تحميل عبر smali).

### بديل: التحميل عبر Smali (loadLibrary)
```bash
python3 inject.py --decoded decoded --so out/libmodmenu.so
```
ثم افتح النشاط الرئيسي (غالباً `smali/.../GameActivity.smali` — قد يختلف الاسم)، ابحث عن `<clinit>` وأضف قبل `return-void`:
```smali
const-string v0, "modmenu"
invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V
```
ثم `apktool b` + zipalign + apksigner بنفس الخطوات فوق. (بهالحالة يشتغل `JNI_OnLoad` أيضاً، والـ constructor موجود بالحالتين.)

### اللمس (حتى تضغط أزرار القائمة)
القائمة مرسومة فوق اللعبة، لكن اللمسات تروح للعبة افتراضياً. حتى توصل للقائمة:
1. أنشئ ملف `decoded/smali/ModMenu.smali`:
```smali
.class public LModMenu;
.super Ljava/lang/Object;
.source "ModMenu.smali"

.method public static native touch(FFI)V
.end method

.method public static forward(Landroid/view/MotionEvent;)Z
    .registers 5
    invoke-virtual {p0}, Landroid/view/MotionEvent;->getActionMasked()I
    move-result v0
    invoke-virtual {p0}, Landroid/view/MotionEvent;->getX()F
    move-result v1
    invoke-virtual {p0}, Landroid/view/MotionEvent;->getY()F
    move-result v2
    invoke-static {v1, v2, v0}, LModMenu;->touch(FFI)V
    const/4 v0, 0x0
    return v0
.end method
```
2. في ملف `GameActivity.smali` أضف تجاوز `dispatchTouchEvent` (عدّل اسم الصنف بعد `invoke-super` ليطابق سطر `.super` الموجود بملفك):
```smali
.method public dispatchTouchEvent(Landroid/view/MotionEvent;)Z
    .registers 3
    invoke-static {p1}, LModMenu;->forward(Landroid/view/MotionEvent;)Z
    invoke-super {p0, p1}, <SUPER_CLASS>;->dispatchTouchEvent(Landroid/view/MotionEvent;)Z
    move-result v0
    return v0
.end method
```
نصيحة: جرّب أولاً بدون هذي الخطوة حتى تتأكد أن الباقي شغال، ثم أضف اللمس.

## دوال كشف ESP (ملف `jni/ESP.cpp`)

سلسلة الوصول للاعبين داخل UE4:
```
GWorld ← GameState ← PlayerArray ← PlayerState ← PawnPrivate   = بيدق اللاعب
GWorld ← OwningGameInstance ← LocalPlayers[0] ← PlayerController
       ← AcknowledgedPawn (أنت) / PlayerCameraManager (الكاميرا)
```

| الدالة | شنو تسوي |
|---|---|
| `ESP::Draw()` | الدالة الرئيسية — تُستدعى كل فريم، تمشي على اللاعبين وترسم الصندوق/الاسم/المسافة |
| `GetWorld()` | تجيب مؤشر `UWorld` من العنوان العالمي GWorld (وتنتظر تحميل `libUE4.so` + حفظ الـ base) |
| `GetLocalPawn(world, outPc)` | توصل لبيدقك أنت عبر GameInstance ← LocalPlayers ← PlayerController (حتى نستثنيك من الرسم) |
| `GetCamera(world, cam)` | تقرأ موقع/اتجاه/زاوية الكاميرا من `PlayerCameraManager` ← `CameraCachePrivate.POV`، وترجّع بيدقك بالكاميرا |
| `WorldToScreen(pos, cam, w, h, out)` | تحوّل نقطة من عالم اللعبة لإحداثيات شاشة بمصفوفة دوران الكاميرا (FRotationMatrix) — خلف الكاميرا ترجّع false |
| `GetActorLocation(actor, out)` | موقع أي بيدق: من `RootComponent.RelativeLocation` أو بدالة `K2_GetActorLocation` إذا ضبطت أوفسيتها |
| `ReadFString(addr)` | تقرأ FString (UTF-16) وتحوّله UTF-8 — لعرض أسماء اللاعبين |
| `GetHealth(actor)` | مكان كود صحة اللاعب (TODO — حالياً يرجّع -1 حتى تضبطه من IDA، شوف التعليق بالملف) |
| `RPtr / RI32 / RF32 / RVec / ReadArray` | مساعدات قراءة ذاكرة آمنة (فحص حدود + فحص محاذاة) وبنية TArray |

الأوفسيتات المطلوبة للـ ESP كلها بـ `Offsets.h` (من IDA): `GWorld`، سلسلة الـ GameInstance/اللاعب المحلي، `PCM_CameraCache` (+`CacheEntry_POV`)، `World_GameState`، `GS_PlayerArray`، `PS_PawnPrivate`، `PS_PlayerNamePrivate`، `Actor_RootComponent`، `SceneComp_RelativeLocation`.

## شنو يشتغل حالياً وشنو يحتاج أوفسيتات؟
| الميزة | الحالة |
|---|---|
| قائمة ImGui فوق اللعبة + عدّاد FPS + زر MOD | ✅ تشتغل مباشرة بعد البناء والتركيب |
| ESP (صندوق + اسم + مسافة بعدّاد لاعبين) | ✅ الكود جاهز بالكامل — يحتاج أوفسيتات ESP من IDA حتى يرسم لاعبين حقيقيين |
| شريط الصحة بالـ ESP | مكان الكود جاهز (`GetHealth`) — يحتاج أوفسيتات مكوّن الصحة من IDA |
| God Mode | يحتاج `Offsets::TakeDamage` من IDA |
| سرعة لاعب/مركبة، ذخيرة لا تنتهي | يحتاج أوفسيتات من IDA — أماكنها جاهزة بالكود مع أمثلة |
| هيكل عظمى (Skeleton) بالـ ESP | خطوة لاحقة — يحتاج أوفسيتات مكوّن الهيكل العظمي |
| فلوس / ألماس لا نهائي | ❌ محمية من السيرفر — ما تنفع بأي مود |

## ملاحظة: إذا اللعبة تستخدم Vulkan
افحص باللوج: `adb logcat | grep -i vulkan`. هذا القالب يرسم على `eglSwapBuffers` (OpenGL ES — وهو الافتراضي لألعاب UE4 على أندرويد). إذا نسختك Vulkan، القائمة ما راح تظهر؛ نقل الرسم لـ Vulkan يحتاج واجهة رسم مختلفة (خطوة متقدمة — تأكد أولاً من نوع الرندر بنسختك).

## استكشاف الأخطاء
- اللوج: `adb logcat -s ModMenu` — لازم تشوف `libUE4.so base = ...` ورسائل نجاح الهوك.
- اللعبة تنهار فوراً: غالباً أوفسيت غلط أو مشكلة بربط المكتبة. جرّب بدون أوفسيتات أولاً (بـ Offsets.h كلها صفر)، وإذا اشتغلت رجّع الأوفسيتات واحد واحد حتى تلگي الغلطان. وإذا ظلت تنهار جرّب طريقة smali البديلة بدل DT_NEEDED.
- القائمة ما تظهر: تأكد من رسالة `ImGui` الجاهز باللوج؛ إذا ما موجودة إما Vulkan أو فشل هوك `eglSwapBuffers`.
- ESP يطلّع تنبيه أصفر على الشاشة: الرسالة نفسها تگلك أي أوفسيت ناقص (GWorld / الكاميرا / GameState).
- صناديق ESP ثابتة بمكانها أو مقلوبة: أوفسيتات الكاميرا غلط — راجع قسم IDA خطوة (هـ).

## ملاحظات أخيرة
- التوقيع المعدّل مختلف عن الرسمي، فلازم تحذف الأصلية قبل التثبيت.
- تحديث اللعبة يكسر الأوفسيتات — أعد استخراجها بـ IDA كل مرة.
- استخدمه على حساب تجريبي وبطريقة مسؤولة، وجرّب الميزات الأولى على التدريب/الأوفلاين.
