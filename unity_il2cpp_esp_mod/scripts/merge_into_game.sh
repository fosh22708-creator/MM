#!/usr/bin/env bash
# merge_into_game.sh - يدمج مكتبة المود (library/) داخل أي APK لعبة Unity IL2CPP
# الاستخدام:
#   ./merge_into_game.sh <original.apk> [output.apk]
# متغيرات اختيارية:
#   KEYSTORE=path.jks KEYALIAS=mod KEYPASS=xxx   (بدونها يُنشأ مفتاح debug تلقائياً)
#   SDK=/path/to/android-sdk                    (لـ zipalign/apksigner إن لم تُوجدا بالـ PATH)
#   METHOD=provider|smali                       (الافتراضي provider)
set -e
cd "$(dirname "$0")/.."
ROOT="$PWD"; LIB="$ROOT/library"
SRC="${1:?usage: merge_into_game.sh <original.apk> [output.apk]}"
OUT="${2:-${SRC%.apk}_mod.apk}"
METHOD="${METHOD:-provider}"

command -v apktool >/dev/null || { echo "[X] apktool غير موجود بالـ PATH"; exit 1; }
[ -f "$LIB/arm64-v8a/libmod.so" ] || { echo "[X] المكتبة غير مبنية — شغّل scripts/build_library.sh أولاً"; exit 1; }
[ -f "$LIB/classes2.dex" ] || { echo "[X] classes2.dex ناقص — شغّل scripts/build_library.sh أولاً"; exit 1; }

WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
echo "[1/6] فك الـ APK ..."
apktool d -f -o "$WORK/work" "$SRC" >/dev/null

echo "[2/6] فحص الـ ABI ونقل libmod.so ..."
found=0
for abi in arm64-v8a armeabi-v7a; do
  if [ -d "$WORK/work/lib/$abi" ] && [ -f "$LIB/$abi/libmod.so" ]; then
    cp "$LIB/$abi/libmod.so" "$WORK/work/lib/$abi/"; found=1; echo "  + lib/$abi/libmod.so"
  elif [ -d "$WORK/work/lib/$abi" ]; then
    echo "  [!] اللعبة فيها lib/$abi لكن المكتبة ما فيها .so لهذا الـ ABI"
  fi
done
[ "$found" = 1 ] || { echo "[X] ما لكيت ABI مطابق باللعبة ولا بالمكتبة"; exit 1; }

echo "[3/6] نقل الـ dex (رقم جديد بعد آخر classesN) ..."
maxdex=1
for d in "$WORK/work"/classes*.dex; do
  [ -e "$d" ] || continue
  n=$(basename "$d" .dex | sed 's/classes//'); [ -z "$n" ] && n=1
  [ "$n" -gt "$maxdex" ] && maxdex=$n
done
cp "$LIB/classes2.dex" "$WORK/work/classes$((maxdex + 1)).dex"
echo "  + classes$((maxdex + 1)).dex"

echo "[4/6] تطبيق طريقة الحقن: $METHOD ..."
if [ "$METHOD" = "smali" ]; then
  python3 "$ROOT/scripts/patch_smali.py" "$WORK/work"
else
  python3 "$ROOT/scripts/patch_manifest.py" "$WORK/work"
fi

echo "[5/6] إعادة بناء + محاذاة ..."
apktool b -o "$WORK/unsigned.apk" "$WORK/work" >/dev/null
ZIPALIGN=""; APKsigner=""
for c in zipalign apksigner; do command -v $c >/dev/null && eval "${c^^}=$(command -v $c)"; done
if [ -n "$SDK" ]; then
  ZIPALIGN=$(find "$SDK/build-tools" -name zipalign | sort -V | tail -1)
  APKsigner=$(find "$SDK/build-tools" -name apksigner | sort -V | tail -1)
fi
"$ZIPALIGN" -f 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"

echo "[6/6] التوقيع ..."
KS="${KEYSTORE:-$WORK/debug.jks}"; ALIAS="${KEYALIAS:-mod}"
[ -f "$KS" ] || keytool -genkey -v -keystore "$KS" -alias "$ALIAS" -keyalg RSA -keysize 2048 \
  -validity 10000 -storepass android -keypass android -dname "CN=Mod,O=Mod,C=IQ" >/dev/null 2>&1
"$APKsigner" sign --ks "$KS" --ks-pass pass:"${KEYPASS:-android}" --key-pass pass:"${KEYPASS:-android}" \
  --ks-key-alias "$ALIAS" --out "$OUT" "$WORK/aligned.apk"
"$APKsigner" verify --verbose "$OUT" | head -3 || true

echo ""
echo "[جاهز] $OUT"
echo "ثبّته بعد حذف اللعبة الأصلية (توقيع مختلف)، ثم افتح اللعبة واضغط MOD."
