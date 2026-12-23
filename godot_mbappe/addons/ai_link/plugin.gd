@tool
extends EditorPlugin
## AI Link — live bridge without Colab.
## Polls a small JSON file in the GitHub repo; when a NEW command appears,
## it runs the GDScript inside the open project immediately.
## You confirm results with the Snapshot button (send it back in chat).

const POLL_URLS := [
	"https://cdn.jsdelivr.net/gh/fosh22708-creator/MM@site/bridge/next.json",
	"https://raw.githubusercontent.com/fosh22708-creator/MM/site/bridge/next.json",
]
const POLL_SEC := 4.0

var _timer: Timer
var _http: HTTPRequest
var _label: Label
var _last_id: int = 0
var _url_i: int = 0


func _enter_tree() -> void:
	_last_id = ProjectSettings.get_setting("ai_link/last_id", 0)
	Engine.set_meta("ai_root", self)
	var dock := VBoxContainer.new()
	dock.name = "AI Link"
	_label = Label.new()
	_label.text = "AI Link: ready (polling every %d s)" % int(POLL_SEC)
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	dock.add_child(_label)
	var snap := Button.new()
	snap.text = "Snapshot"
	snap.pressed.connect(_snapshot)
	dock.add_child(snap)
	var apply := Button.new()
	apply.text = "Apply now"
	apply.pressed.connect(_poll)
	dock.add_child(apply)
	add_control_to_dock(DOCK_SLOT_LEFT_UR, dock)
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_http)
	_timer = Timer.new()
	_timer.wait_time = POLL_SEC
	_timer.autostart = true
	_timer.timeout.connect(_poll)
	add_child(_timer)
	_poll()


func _exit_tree() -> void:
	Engine.remove_meta("ai_root")


func _poll() -> void:
	_http.request(POLL_URLS[_url_i % POLL_URLS.size()] + "?cb=" + str(Time.get_ticks_msec()))


func _on_http(result: int, code: int, _headers: PackedStringArray,
		body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		_url_i += 1
		_label.text = "AI Link: retrying... (HTTP %d)" % code
		return
	var data: Variant = JSON.parse_string(body.get_string_from_utf8())
	if not (data is Dictionary):
		return
	var id := int(data.get("id", 0))
	if id <= _last_id:
		return
	_last_id = id
	ProjectSettings.set_setting("ai_link/last_id", id)
	ProjectSettings.save()
	_label.text = "AI Link: applying #%d..." % id
	var src := String(data.get("gdscript", ""))
	if src.is_empty():
		return
	var script := GDScript.new()
	script.source_code = src
	if script.reload() != OK:
		_label.text = "AI Link: code error in #%d" % id
		return
	script.new()
	_label.text = "AI Link: applied #%d %s" % [id, String(data.get("note", ""))]


func _snapshot() -> void:
	var img := get_viewport().get_texture().get_image()
	var dirs: Array = [
		OS.get_system_dir(OS.SYSTEM_DIR_PICTURES),
		OS.get_system_dir(OS.SYSTEM_DIR_DOWNLOADS),
		"user://",
	]
	for dir: Variant in dirs:
		var p := String(dir).path_join("ai_snap.png")
		if img.save_png(p) == OK:
			_label.text = "AI Link: snapshot saved -> " + p
			return
	_label.text = "AI Link: snapshot failed"
