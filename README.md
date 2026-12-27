<a name="top"></a>
<h1 align="center">NWN Movable Panels</h1>
<p align="center">
  <b>Drag game windows and resize the interface while you play</b><br>
  <b>Перемещение окон и настройка масштаба во время игры</b><br>
  <i>Neverwinter Nights: Enhanced Edition · Steam · Windows x64</i>
</p>
<p align="center">
  <img alt="Version 1.1.0" src="https://img.shields.io/badge/version-1.1.0-B38B52?style=flat-square">
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-2373B4?style=flat-square">
  <img alt="Single-player" src="https://img.shields.io/badge/NWN%3AEE-single--player-3F826B?style=flat-square">
</p>
<p align="center"><a href="#english">English</a> · <a href="#русский">Русский</a></p>

[![Character sheet at 130% · Лист персонажа при 130%](docs/screenshots/ultrawide.png)](#screenshots)

## English

On an ultrawide monitor, reading a conversation in the far corner can mean looking away from the action. Drag the speaker’s name toward the middle of the screen. The next conversation opens where you left it.

**New in 1.1.0** — When you change the UI scale during play, the helper asks the game to redraw TrueType text at the new size and updates the NUI scale. Try 130% on a 3440×1440 display. This works with the original fonts. PostAntiqua is optional and distributed separately.

**Compatibility** — Windows x64, single-player, Steam NWN:EE **89.8193.37-17** (build 20277208). The helper checks the SHA-256 of `nwmain.exe` before attaching. Other executables are unsupported. The release includes Python. No module edits or new campaign are required.

### Install

1. Close NWN. Download [NWNMovablePanels-1.1.0-Windows-x64.zip](https://github.com/NikitaLozinsky/nwn-movable-panels/releases/download/v1.1.0/NWNMovablePanels-1.1.0-Windows-x64.zip) from GitHub Releases. GitHub’s automatic Source code downloads require a build.
2. In Steam, open the game’s local files. Extract the entire archive into `mods` beside the game’s `bin` and `data` directories. Check that `mods\NWNMovablePanels\NWNMovablePanels.exe` and its `_internal` directory are together.
3. Run `Enable.cmd` once. Launch the game normally from Steam or the original shortcut. For a single session without automatic startup, run `NWNMovablePanels.exe` directly instead.

### Controls

| Action | Control |
| --- | --- |
| Move a window | Hold the left mouse button on its title and drag |
| Move a conversation | Drag the speaker’s name beside the portrait |
| Move the map | Drag the gap between the zoom buttons and the close button |
| Increase / decrease interface size | Ctrl + Plus or Ctrl + Minus, in 10 percentage point steps |
| Return to 100% for this session | Ctrl + 0 |
| Save the current size for future sessions | Ctrl + Shift + 0 |
| Reset positions at the current resolution | Ctrl + Alt + Backspace |

Try **130%** for 3440×1440. The game scales text and controls together. The maximum depends on the window size. While the map is open, the helper temporarily uses 100% to align terrain, pins and buttons. Close the map to restore your selection. Keep the game’s own UI scale at 100% and use the shortcuts above.

Positions are saved per resolution. A merchant’s window and the inventory beside it have separate positions. The journal and character sheet also support dragging. Other panels and custom UI replacements have limited testing.

### Optional reading setup for 3440×1440

1. With NWN closed, back up any existing `fnt_default_hr.ttf` in `Documents\Neverwinter Nights\override` and `scale.json` in `%LOCALAPPDATA%\NWN-Work\MovablePanels`. Note your current font and UI settings.
2. Download [More readable font (PostAntiqua Roman)](https://www.nexusmods.com/neverwinter/mods/944) separately. Copy **only** `fnt_default_hr.ttf` into that override folder. Leave `fnt_maintext.ttf` untouched. The first font covers conversations and some other text fields. The second affects headings and menus. Replacing both hid the character’s surname in our test.
3. Enable the high-resolution font (`ui.large-font = true`) and keep the game UI at 100%. With the helper active, press **Ctrl + 0**, then **Ctrl + Plus** three times and **Ctrl + Shift + 0** to save 130%. This setting scales the whole UI. The font override loads at game startup even if the helper is disabled.

**Undo this setup** with NWN closed. Restore both files from backup. If either file was absent, remove only the corresponding file you added. Restore the previous game settings. Keep `positions.json` to retain window positions. [Screenshots and test version](#screenshots).

### How it runs and how to remove it

`Enable.cmd` adds a shortcut to the current user’s Windows Startup folder and starts a background watcher. It checks the foreground application once a second. When this installation of NWN becomes active, a second process reads and updates interface data in game memory. It exits with NWN. The watcher remains available for the next session. The Steam shortcut and game executable stay unchanged.

To update, exit NWN, run `Disable.cmd`, wait for the helper to exit, replace the mod folder and run `Enable.cmd`. To uninstall, stop after disabling and delete the mod folder. Settings and logs remain in `%LOCALAPPDATA%\NWN-Work\MovablePanels`. Remove only `positions.json` and `scale.json` to clear preferences. For troubleshooting see `panels.log` and `autostart.log`. If a game update changes the executable, wait for a compatible build.

### Build from source

Run `build.cmd` from the repository with Windows x64 and Python 3.13 x64. It creates a virtual environment, installs pinned build dependencies, runs tests and writes the ZIP, SHA-256 checksum and release notes to `dist`. To run just the tests use `py -3.13 -B tests.py`. No game profile is needed for these tests.

NikitaLozinsky · Unofficial community mod · [Русский](#русский) · [Back to top](#top)

## Русский

На широком экране окно разговора оказывается далеко от персонажей. Потяни за имя собеседника и поставь окно там, где удобно читать. Следующий разговор откроется на том же месте.

**Новое в 1.1.0** — При изменении масштаба во время игры мод обновляет масштаб NUI и просит игру перерисовать текст TrueType в новом размере. Для 3440×1440 попробуй 130%. Функция работает со стандартными шрифтами. PostAntiqua можно установить отдельно.

**Совместимость** — одиночная игра, Windows x64, Steam NWN:EE **89.8193.37-17** (сборка 20277208). Перед подключением программа сверяет SHA-256 файла `nwmain.exe`. Другие сборки не поддерживаются. Python входит в архив. Начинать кампанию заново не нужно.

### Установка

1. Закрой игру. Скачай [NWNMovablePanels-1.1.0-Windows-x64.zip](https://github.com/NikitaLozinsky/nwn-movable-panels/releases/download/v1.1.0/NWNMovablePanels-1.1.0-Windows-x64.zip) из GitHub Releases. Архивы Source code требуют сборки.
2. Открой локальные файлы игры через Steam. Распакуй архив целиком в папку `mods` рядом с `bin` и `data`. Проверь, что файл `mods\NWNMovablePanels\NWNMovablePanels.exe` и каталог `_internal` лежат рядом.
3. Один раз запусти `Enable.cmd`. Теперь можно открывать игру через Steam или родной ярлык. Для разового запуска без автозагрузки открой `NWNMovablePanels.exe` напрямую.

### Управление

| Действие | Управление |
| --- | --- |
| Переместить окно | Удерживай ЛКМ на заголовке и двигай мышь |
| Переместить диалог | Потяни за имя справа от портрета |
| Переместить карту | Потяни за полоску между кнопками масштаба и крестиком |
| Увеличить или уменьшить интерфейс | Ctrl и плюс или минус, шаг 10 процентных пунктов |
| Вернуть 100% на текущий сеанс | Ctrl + 0 |
| Сохранить выбранный масштаб для следующих запусков | Ctrl + Shift + 0 |
| Сбросить позиции при текущем разрешении | Ctrl + Alt + Backspace |

Для 3440×1440 попробуй **130%**. Вместе с текстом увеличиваются кнопки и окна. Предел зависит от разрешения. Пока открыта карта, масштаб временно возвращается к 100%, чтобы местность, отметки и рамка совпадали. Закрой карту, и выбранный размер вернётся. В настройках самой игры оставь 100%.

Мод запоминает позиции для каждого разрешения. Окно торговца и инвентарь справа от него перемещаются независимо. Также проверены журнал и лист персонажа. Другие окна и совместимость со сторонними заменами интерфейса проверены частично.

### Настройка для чтения при 3440×1440

1. Закрой игру. Если в `Документы\Neverwinter Nights\override` уже есть `fnt_default_hr.ttf`, сохрани его копию. Так же сохрани `scale.json` из `%LOCALAPPDATA%\NWN-Work\MovablePanels`. Запиши исходные настройки шрифта и масштаба игры.
2. Отдельно скачай [More readable font (PostAntiqua Roman)](https://www.nexusmods.com/neverwinter/mods/944). Скопируй в папку override **только** `fnt_default_hr.ttf`. Он меняет начертание в диалогах и части текстовых полей. Оставь `fnt_maintext.ttf` без изменений. Он влияет на меню и заголовки. При замене обоих файлов в заголовке листа персонажа пропадала фамилия.
3. Включи шрифт высокого разрешения (`ui.large-font = true`) и оставь штатный масштаб 100%. Когда мод активен, нажми **Ctrl + 0**, трижды **Ctrl + плюс**, затем **Ctrl + Shift + 0**. Мод сохранит 130% для всего интерфейса. Игра загружает шрифт при запуске даже после отключения мода.

**Откат настройки.** Закрой игру и верни оба файла из резервных копий. Если файла до установки не было, удали только добавленный файл. Верни прежние настройки игры. Сохрани `positions.json`, чтобы окна остались на своих местах. [Снимки и версия проверки](#screenshots).

### Автозагрузка, обновление и удаление

`Enable.cmd` добавляет ярлык в автозагрузку текущего пользователя Windows. Фоновая программа раз в секунду проверяет, какое приложение активно. Когда открывается эта копия NWN, отдельный процесс читает и меняет параметры интерфейса в памяти игры. После выхода из игры он завершается. Фоновая программа остаётся ждать следующего запуска. Исполняемый файл игры и ярлык Steam остаются без изменений.

Для обновления закрой игру, запусти `Disable.cmd`, дождись завершения программы, замени папку мода и запусти `Enable.cmd`. Для удаления после отключения удали папку мода. Настройки и журналы остаются в `%LOCALAPPDATA%\NWN-Work\MovablePanels`. Для полного сброса настроек достаточно удалить `positions.json` и `scale.json`. Для диагностики используй `panels.log` и `autostart.log`. Если обновление игры изменило исполняемый файл, понадобится совместимая версия мода.

### Сборка из исходников

Для сборки нужны Windows x64 и Python 3.13 x64. Запусти `build.cmd` из репозитория. Скрипт создаст виртуальное окружение, установит зависимости, выполнит тесты и положит ZIP, контрольную сумму и описание релиза в `dist`. Отдельно тесты запускаются командой `py -3.13 -B tests.py`. Игровой профиль для них не нужен.

NikitaLozinsky · Неофициальный мод · [English](#english) · [Наверх](#top)

## Screenshots

**130% · Russian UI · 3438×1438** — The wide preview above is scaled down. Open each panel below at its original size. Captured with 1.1.0 and the optional PostAntiqua font override. The font is installed separately.

**130% · Русский интерфейс · 3438×1438** — Общий вид вверху уменьшен. Нажми на снимок окна, чтобы открыть его в исходном размере. Снимки сделаны с версией 1.1.0 и дополнительным шрифтом PostAntiqua. Шрифт устанавливается отдельно.

| Inventory · Инвентарь | Shop · Магазин |
| --- | --- |
| [![Inventory](docs/screenshots/inventory.png)](docs/screenshots/inventory.png) | [![Shop](docs/screenshots/shop.png)](docs/screenshots/shop.png) |
| **Item · Предмет** | **Spell · Заклинание** |
| [![Potion](docs/screenshots/potion.png)](docs/screenshots/potion.png) | [![Magic Missile](docs/screenshots/spell.png)](docs/screenshots/spell.png) |

[Back to top · Наверх](#top)
