# التحكم ببلندر عبر Blender MCP (مثل فيديوهات Claude + Blender)

نفس الإعداد المثبّت والمختبَر في هذا المشروع:

## المكوّنات
1. **إضافة MCP داخل بلندر**: `addon.py` من مشروع mcp-for-blender (تُركَّب في
   `~/.config/blender/4.2/scripts/addons/blendermcp.py`) وتُفعَّل من Preferences.
   زرها في بلندر: **Connect to Claude** — تفتح خادماً على `localhost:9876`.
2. **خادم MCP** (يربط الذكاء الاصطناعي بالخادم أعلاه): `pip install blender-mcp`
   ثم يُستدعى الأمر `blender-mcp` من عميل MCP (Claude Desktop / Claude Code...).
3. **إضافة سيارتنا** `bmw_m4_generator.zip` — أزرارها (`bpy.ops.bmw.*`) تُستدعى
   عبر أداة `execute_blender_code` في MCP أيضاً.

## أدوات MCP الأساسية
- `get_scene_info` — قراءة المشهد الحالي
- `execute_blender_code` — تنفيذ أي كود bpy (بناء/تلوين/تعديل...)
- `look` / `get_viewport_screenshot` — رؤية نافذة العرض (تحتاج واجهة رسومية)

## ملاحظات بيئتنا (بلا واجهة رسومية)
- بلندر يعمل هنا كوحدة `bpy` بلا نافذة؛ عطّلنا فحص `bpy.app.background` في نسختنا
  المحلية ونضخّ `server._drain_command_queue()` يدوياً على الخيط الرئيسي.
- أداة `look` تنهار بلا libEGL — نستخدم رندر Cycles كـ«عين» بدلاً منها.
- جُلسة حيّة موثّقة في `bmw-mcp-live.png`: بناء السيارة ثم تلوينها أحمر عبر MCP.

## مثال أمر عبر MCP
```json
{"name": "execute_blender_code", "arguments": {"code": "import bpy\nbpy.ops.bmw.build_car()\nbpy.context.scene.bmw_props.paint_color = (0.65, 0.04, 0.05)"}}
```
