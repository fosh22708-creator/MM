# -*- coding: utf-8 -*-
# MM AI Bridge — جسر الذكاء الاصطناعي داخل بلندر
# يعمل كخيط خلفي داخل بلندر نفسه: يستقبل كود Python على المنفذ 9877
# وينفذه في الخيط الرئيسي لبلندر (آمن تماماً مع bpy)
import bpy
import socket
import threading
import queue
import json
import time
import traceback

RESULTS = {}
CMDQ = queue.Queue()


def _tick():
    """ينفذ الأوامر في الخيط الرئيسي لبلندر (عبر مؤقت التطبيق)."""
    try:
        while True:
            cid, code = CMDQ.get_nowait()
            try:
                env = {"bpy": bpy, "__name__": "__mm_ai__"}
                exec(compile(code, "<mm-ai>", "exec"), env)
                RESULTS[cid] = {"status": "ok", "out": ""}
            except Exception:
                RESULTS[cid] = {"status": "err", "out": traceback.format_exc()}
    except queue.Empty:
        pass
    return 0.3


bpy.app.timers.register(_tick, persistent=True)


def _server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 9877))
    srv.listen(8)
    print("[MM-AI] الجسر يستمع على 127.0.0.1:9877", flush=True)
    while True:
        try:
            conn, _ = srv.accept()
            conn.settimeout(900)
            data = b""
            while b"\n__END__\n" not in data:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                data += chunk
            raw = data.decode("utf-8", "replace").split("\n__END__\n")[0]
            try:
                msg = json.loads(raw)
                cid = str(msg["id"])
                code = str(msg["code"])
            except Exception as e:
                conn.sendall(json.dumps({"status": "err", "out": "طلب غير صالح: %s" % e}).encode())
                conn.close()
                continue
            RESULTS[cid] = None
            CMDQ.put((cid, code))
            t0 = time.time()
            while RESULTS.get(cid) is None and time.time() - t0 < 900:
                time.sleep(0.1)
            res = RESULTS.pop(cid, None) or {"status": "err", "out": "انتهت المهلة"}
            conn.sendall(json.dumps(res).encode())
            conn.close()
        except Exception:
            pass


threading.Thread(target=_server, daemon=True).start()
print("[MM-AI] جسر الذكاء الاصطناعي جاهز ✅", flush=True)
