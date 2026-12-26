AndroidManifest معدّل للتوافق مع مود منيو ESP
اللعبة: OneState RP (com.Chillgaming.oneState) v1.5.1

التعديل الوحيد: إضافة ModInitProvider داخل <application> (آخر سطر قبل </application>):
  <provider android:name="com.modmenu.ModInitProvider"
      android:authorities="com.Chillgaming.oneState.modmenu.init"
      android:exported="false" android:initOrder="2147483647" />

الملفات:
- AndroidManifest.xml        : النسخة الثنائية المعدّلة (جاهزة للاستبدال داخل الـ APK مباشرة)
- AndroidManifest_text.xml   : النسخة النصية المعدّلة (للصق بمحرر MT Manager النصي)

طريقة الاستخدام:
1) هذا الملف وحده ما يكفي - أضف أيضاً لمجلدات الـ APK:
   - libmod.so  إلى  lib/arm64-v8a/   (من حزمة mod-library-ready.zip)
   - classes2.dex إلى جذر الـ APK (رقم جديد إن وُجد ملف بنفس الاسم أصلاً)
2) استبدل AndroidManifest.xml الأصلي بالنسخة الثنائية المعدّلة هنا
   (أو الصق النصية بمحرر MT Manager واحفظ).
3) وقّع الـ APK بمفتاح جديد (MT Manager > Signature) - التوقيع الأصلي سيبطل.
4) احذف اللعبة الأصلية أولاً ثم ثبّت المعدّلة.
5) شغّل اللعبة واضغط زر MOD، وتأكد من قسم LOG داخل القائمة.

ملاحظة: استخدم نفس الـ base.apk اللي استخرجت منه هذا المانيفست حصراً.
