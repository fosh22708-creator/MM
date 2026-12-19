#!/usr/bin/env bash
# Validate a Godot project: bash check.sh <project_dir>
set -u
PROJECT_DIR="${1:-.}"
echo "🔍 فحص مشروع Godot: $PROJECT_DIR"
[ -f "$PROJECT_DIR/project.godot" ] || { echo "❌ project.godot غير موجود"; exit 1; }
if command -v godot >/dev/null 2>&1; then
  echo "▶ تشغيل headless (يجب أن يكون النص نظيفاً)..."
  godot --headless --path "$PROJECT_DIR" --quit 2>&1 | grep -Ei "error|script|parse" && echo "⚠️ راجع التحذيرات أعلاه" || echo "✅ لا أخطاء!"
else
  echo "ℹ️ Godot غير مثبت هنا — فحص أساسي فقط:"
  for f in project.godot scenes/main.tscn scripts/player.gd scripts/game.gd; do
    [ -f "$PROJECT_DIR/$f" ] && echo "  ✅ $f" || echo "  ❌ $f ناقص"
  done
fi
