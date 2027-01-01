extends SceneTree

# Pilote des captures, GIF et vidéo de présentation : un bot joue à la place du
# joueur (avec quelques erreurs).
#
# Scénarios (variable d'environnement SCENARIO) :
# - media : une seule partie dont ./generate_media.sh tire toutes les captures et
#   tous les GIF. Écrit dans le dossier OUT :
#     shots/Screenshot_*.png             captures, à la taille de la fenêtre
#     menu/, training/, arcade/ %05d.png images des GIF, à la taille d'origine du jeu
#   ONLY=screenshots ou ONLY=gif : n'écrit que les unes ou les autres
# - promo_menu, promo_training, promo_arcade : extraits de la vidéo de promotion
#   (tools/promo_video.sh), à enregistrer avec --write-movie
#
# En fin de scénario, crée le fichier COMPLETE (variable d'environnement) : son
# absence signale au script shell une partie interrompue.
#
# Attention : modifie les données utilisateur du jeu (paramètres, progression) ;
# les scripts shell le lancent avec un XDG_DATA_HOME temporaire.

const LEVEL_SCENE := "res://src/Levels/level.tscn"
const MENU_SCENE := "res://src/UI/Screens/Menu.tscn"
const LEVEL := 3
const PROMO_MENU_DURATION := 5.0
const PROMO_LEVEL_DURATION := 15.0
# taille d'origine du jeu : la fenêtre (1440x810) est un multiple exact
const GIF_SIZE := Vector2i(480, 270)
const ERROR_RATE := 0.07

var _scenario := OS.get_environment("SCENARIO")
var _out := OS.get_environment("OUT")
var _only := OS.get_environment("ONLY")
# extrait en cours d'enregistrement (sous-dossier de OUT), vide sinon
var _clip := ""
var _clip_frame := 0
var _level
var _bot_enabled := false
var _bot_cooldown := 0.0
var _force_error := false
var _error_rate := ERROR_RATE


func _initialize():
	seed(42)
	_run.call_deferred()


func _run():
	var game = root.get_node("GlobalGame")
	game.loadLanguage("en")
	game.loadKeyboardLayout(game.KEYBOARD_LAYOUT.AZERTY)
	game.loadDifficulty(game.LEVEL_DIFFICULTY.EASY)
	game.setKeyboardShown(true)

	match _scenario:
		"media":
			await _play_media(game)
		"promo_menu":
			_save_demo_scores(game)
			await _show_menu()
			await _wait(PROMO_MENU_DURATION)
		"promo_training", "promo_arcade":
			game.setGameMode(game.GAME_MODE.WORDS if _scenario == "promo_arcade" else game.GAME_MODE.LEARN)
			await _start_level()
			await _press_ready_keys()
			_bot_enabled = true
			await _wait(PROMO_LEVEL_DURATION - 3.0)
		_:
			push_error("Scénario inconnu : %s" % _scenario)
			quit(1)
			return
	_mark_complete()
	quit()


# Toutes les captures et tous les GIF en une seule partie. Les captures sont prises
# pendant les extraits enregistrés ; l'écran des niveaux vient en dernier, car ses
# scores de démonstration changeraient le bilan de niveau (record).
func _play_media(game):
	RenderingServer.frame_post_draw.connect(_record_frame)

	_save_demo_scores(game)
	var menu = await _show_menu()
	_start_clip("menu")
	await _wait(1.0)
	await _shot("Screenshot_06_menu")
	await _wait(PROMO_MENU_DURATION - 1.0)
	_clip = ""
	menu.free()

	game.setGameMode(game.GAME_MODE.LEARN)
	await _start_level()
	_start_clip("training")
	await _press_ready_keys("Screenshot_03_ready")
	_bot_enabled = true
	await _wait(8.5)
	await _calm_shot("Screenshot_01_training")
	await _wait(1.5)
	_force_error = true
	while _force_error:
		await process_frame
	await _wait(0.35)
	await _shot("Screenshot_04_error")
	await _wait(2.5)
	_clip = ""

	# fin de niveau réussie : il ne reste que deux ennemis à vaincre, après une
	# partie bien jouée (bilan réaliste)
	_level._killed_in_level = _level._get_kills_to_pass() - 2
	_level._good_keys = 52
	_level._errors = 2
	_level._missed = {"l": 2}
	root.get_node("GlobalPlayer")._score = 610
	_error_rate = 0.0
	while not _level._can_close_stats:
		await process_frame
	await _wait(0.3)
	await _shot("Screenshot_05_stats")
	_bot_enabled = false
	_error_rate = ERROR_RATE
	_level.free()

	game.setGameMode(game.GAME_MODE.WORDS)
	await _start_level()
	_start_clip("arcade")
	await _press_ready_keys()
	_bot_enabled = true
	await _wait(7.5)
	await _calm_shot("Screenshot_02_arcade")
	await _wait(5.0)
	_clip = ""
	_bot_enabled = false
	_level.free()

	game.setGameMode(game.GAME_MODE.LEARN)
	game.unlockLevel(6)
	for level in range(1, 6):
		game.saveLevelScore(level, 400 + level * 130)
	menu = await _show_menu()
	menu._on_play_button_pressed(game.GAME_MODE.LEARN)
	await _wait(0.5)
	await _shot("Screenshot_07_levels")


# scores de démonstration (les données sont vierges au départ)
func _save_demo_scores(game):
	game.setGameMode(game.GAME_MODE.LEARN)
	game.saveHighScore(1840, 6)
	game.setGameMode(game.GAME_MODE.WORDS)
	game.saveHighScore(1320, 4)


func _start_clip(clip: String):
	DirAccess.make_dir_recursive_absolute(_out.path_join(clip))
	_clip_frame = 0
	_clip = clip


# appelé après le rendu de chaque image
func _record_frame():
	if _clip == "" or _only == "screenshots":
		return
	var image := root.get_texture().get_image()
	image.resize(GIF_SIZE.x, GIF_SIZE.y, Image.INTERPOLATE_NEAREST)
	image.save_png(_out.path_join("%s/%05d.png" % [_clip, _clip_frame]))
	_clip_frame += 1


func _mark_complete():
	var path := OS.get_environment("COMPLETE")
	if path != "":
		FileAccess.open(path, FileAccess.WRITE).store_string(_scenario)


func _show_menu():
	var menu = load(MENU_SCENE).instantiate()
	root.add_child(menu)
	await process_frame
	return menu


func _start_level():
	root.get_node("GlobalGame").resetGame(LEVEL)
	_level = load(LEVEL_SCENE).instantiate()
	root.add_child(_level)
	await process_frame


# ready_shot : capture à prendre après la première touche (facultatif)
func _press_ready_keys(ready_shot := ""):
	await _wait(1.4)
	for key in _level._ready_keys.duplicate():
		_press(key)
		if ready_shot != "":
			await _wait(0.6)
			await _shot(ready_shot)
			ready_shot = ""
		else:
			await _wait(0.3)
	await _wait(0.8)


func _wait(seconds: float):
	await create_timer(seconds).timeout


func _press(key: String):
	var event := InputEventKey.new()
	event.keycode = OS.find_keycode_from_string(key.to_upper())
	event.unicode = key.unicode_at(0)
	event.pressed = true
	Input.parse_input_event(event)
	var release: InputEventKey = event.duplicate()
	release.pressed = false
	Input.parse_input_event(release)


func _shot(shot_name: String):
	if _only == "gif":
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(_out.path_join("shots"))
	root.get_texture().get_image().save_png(_out.path_join("shots/%s.png" % shot_name))


# le bot s'arrête le temps que les animations de frappe se terminent
func _calm_shot(shot_name: String):
	_bot_enabled = false
	await _wait(0.6)
	await _shot(shot_name)
	_bot_enabled = true


func _process(delta: float) -> bool:
	if not _bot_enabled or not is_instance_valid(_level):
		return false
	_bot_cooldown -= delta
	if _bot_cooldown > 0 or _level._is_level_starting or _level._is_showing_stats or _level._queue.is_empty():
		return false
	var target = _level._queue[0]
	# on attend que l'ennemi soit à l'écran (parfois on se rue sur lui)
	if target.position.x - _level._screen_left() > _level.DASH_MAX_SCREEN_X - 30:
		return false
	var expected: String = target.get_next_key()
	if _force_error or randf() < _error_rate:
		_force_error = false
		var keys: Array = _level._get_level_keys().filter(func(key): return key != expected)
		_press(keys.pick_random())
		_bot_cooldown = 0.5
		return false
	_press(expected)
	# frappes plus rapides à l'intérieur d'un mot
	_bot_cooldown = randf_range(0.12, 0.22) if target.keys.size() > 0 else randf_range(0.25, 0.45)
	return false
