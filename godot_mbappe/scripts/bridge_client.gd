extends Node
## AI Link — runtime client. The GAME updates ITSELF while you play:
## polls a tiny JSON in the GitHub repo every few seconds and applies
## live tweaks (camera, speeds, anything). No Colab, no editor needed.

const URLS := [
	"https://raw.githubusercontent.com/fosh22708-creator/MM/arena/675f5065-mm/bridge/next.json",
	"https://cdn.jsdelivr.net/gh/fosh22708-creator/MM@arena/675f5065-mm/bridge/next.json",
]
const POLL_SEC := 10.0  # lighter background traffic

var _http: HTTPRequest
var _label: Label
var _last_id: int = 0
var _url_i: int = 0
var _tries: int = 0


func _ready() -> void:
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_done)
	var layer := CanvasLayer.new()
	layer.layer = 90
	add_child(layer)
	_label = Label.new()
	_label.position = Vector2(18.0, 62.0)
	_label.add_theme_color_override("font_color", Color(0.7, 1.0, 0.7, 0.8))
	_label.add_theme_font_size_override("font_size", 16)
	_label.text = "AI Link: starting..."
	layer.add_child(_label)
	var timer := Timer.new()
	timer.wait_time = POLL_SEC
	timer.autostart = true
	timer.timeout.connect(_poll)
	add_child(timer)
	_poll()


func _poll() -> void:
	_tries += 1
	_http.request(URLS[_url_i % URLS.size()] + "?cb=" + str(Time.get_ticks_msec()))


func _on_done(result: int, code: int, _headers: PackedStringArray,
		body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		_url_i += 1
		_label.text = "AI Link: retry %d (HTTP %d)" % [_tries, code]
		return
	var d: Variant = JSON.parse_string(body.get_string_from_utf8())
	if not (d is Dictionary):
		return
	var id := int(d.get("id", 0))
	if id <= _last_id:
		_label.text = "AI Link: ok #%d" % _last_id
		return
	_last_id = id
	var note := String(d.get("note", ""))
	_label.text = "AI Link: applied #%d %s" % [id, note]
	# --- live code swap (replaces a script and hot-reloads it) ---
	var run := String(d.get("run", ""))
	if not run.is_empty():
		var s := GDScript.new()
		s.source_code = run
		if s.reload() == OK:
			s.new()
		else:
			_label.text = "AI Link: run error #%d" % id
	# --- live runtime tweaks (property sets on running nodes) ---
	var rt: Variant = d.get("runtime", {})
	if rt is Dictionary:
		var rig := get_tree().get_first_node_in_group("camera_rig")
		for k: Variant in (rt as Dictionary).keys():
			var prop := String(k)
			var value: Variant = (rt as Dictionary)[k]
			if rig != null and prop in rig:
				rig.set(prop, value)
				if rig.has_method("apply_live"):
					rig.call("apply_live")
			elif prop == "sprint_speed" or prop == "walk_speed":
				var pl := get_tree().get_first_node_in_group("player")
				if pl != null and prop in pl:
					pl.set(prop, value)
