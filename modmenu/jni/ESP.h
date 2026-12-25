#pragma once

// =====================================================================
// كشف ESP لـ Unreal Engine 4: يرسم صناديق + أسماء + مسافة حول اللاعبين.
// الدوال الداخلية موجودة بملف ESP.cpp — وشرحها بالـ README.
// كل الأوفسيتات تُقرأ من Offsets.h (تُستخرج بـ IDA Pro).
// =====================================================================
namespace ESP {

struct FVector { float x = 0.f, y = 0.f, z = 0.f; };
struct FRotator { float pitch = 0.f, yaw = 0.f, roll = 0.f; };

// تُستدعى كل فريم من Menu.cpp (داخل هوك الرسم eglSwapBuffers)
void Draw();

} // namespace ESP
