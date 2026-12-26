"""Russian translation. Keys are the English source strings passed to tr()."""

STRINGS = {
    # ---- app / main window ----
    "yt-dnld is already running — switch to its window.": "yt-dnld уже запущен — переключитесь на его окно.",
    "yt-dnld {v} — download and update channels and playlists": "yt-dnld {v} — скачивание и обновление каналов и плейлистов",
    "Main": "Главная",
    "New project": "Новый проект",
    "Download a channel or playlists by URL": "Скачать канал или плейлисты по ссылкам",
    "Import downloaded": "Импорт скачанных",
    "Add folders you already downloaded": "Добавить уже скачанные папки",
    "Check for new videos": "Проверить обновление видео",
    "Check every project for new videos": "Проверить новые видео во всех проектах",
    "Download new everywhere": "Скачать новые во всех",
    "Download everything new in every project, without checking first":
        "Без предварительной проверки докачать всё новое во всех проектах",
    "Settings": "Настройки",
    "Update yt-dlp": "Обновить yt-dlp",
    "Help": "Справка",
    "<b>Projects</b> (double-click — video log, right-click — actions)":
        "<b>Проекты</b> (двойной щелчок — журнал видео, правый щелчок — действия)",
    "Check": "Проверить",
    "Download new": "Скачать новые",
    "Video log": "Журнал видео",
    "Edit": "Изменить",
    "Open folder": "Открыть папку",
    "<b>Jobs</b>": "<b>Задачи</b>",
    "Stop": "Остановить",
    "Stop all": "Остановить все",
    "Clear finished": "Убрать завершённые",
    "Project": "Проект",
    "Downloads by": "Скачивание",
    "Host / sources": "Хостинг / источники",
    "Downloaded": "Скачано",
    "New": "Новых",
    "Last check": "Последняя проверка",
    "Status": "Состояние",
    "Folder": "Папка",
    "Job": "Задача",
    "Progress": "Прогресс",
    "Details": "Подробности",
    "Select a job to see its output.": "Выберите задачу, чтобы увидеть её вывод.",
    "channel": "канал",
    "playlist": "плейлист",
    "video": "видео",
    "blog": "блог",
    "yt-dnld": "программа",
    "script": "скрипт",
    "project script": "скрипт проекта",
    "folder not found": "папка не найдена",
    "Project folders not found: {list}": "Не найдены папки проектов: {list}",
    "Rescanned projects (URLs found): {list}": "Пересканированы проекты (найдены ссылки): {list}",
    "Projects": "Проекты",
    "Select a project in the list.": "Выберите проект в списке.",
    "{folder} already has a project — the URLs were added to it.":
        "В папке {folder} уже есть проект — ссылки добавлены в него.",
    "Rescanned: {name} — review and save": "Пересканировано: {name} — проверьте и сохраните",
    "Remove project": "Убрать проект",
    "Remove “{name}” from yt-dnld?\nFiles and videos in the folder stay where they are.":
        "Убрать «{name}» из программы?\nФайлы и видео в папке останутся на месте.",
    "Import": "Импорт",
    "Imported projects: {n}. Press “Check for new videos” to find new videos and store their titles.":
        "Импортировано проектов: {n}. Нажмите «Проверить обновление видео», чтобы найти новые видео и сохранить названия.",
    "Run the project script ({s})": "Запустить скрипт проекта ({s})",
    "Video log…": "Журнал видео…",
    "Edit…": "Изменить…",
    "Rescan folder…": "Пересканировать папку…",
    "Remove from yt-dnld…": "Убрать из программы…",
    "Download new videos in every project (projects with their own script run it)?":
        "Докачать новые видео во всех проектах (для проектов со своим скриптом — запустить скрипт)?",
    "A check is already running.": "Проверка уже идёт.",
    "No projects yet. Add a new one or import downloaded folders.":
        "Нет проектов. Добавьте новый или импортируйте скачанные.",
    "checking…": "проверка…",
    "See README.md and the docs folder next to the program.": "Смотрите README.md и папку docs рядом с программой.",
    "yt-dlp not found ({os}). Install it in a terminal:\n\n{cmd}":
        "yt-dlp не найден ({os}). Установите его в терминале:\n\n{cmd}",
    "yt-dlp is installed as a {os} package.\nUpdate it in a terminal:\n\n{cmd}":
        "yt-dlp установлен пакетом {os}.\nОбновите его в терминале:\n\n{cmd}",
    "check failed": "ошибка проверки",
    "new: {n}": "новых: {n}",
    "updated": "обновлено",
    "finished with errors": "были ошибки",
    "rate-limited (HTTP 429), try again later": "сайт ограничил запросы (429), повторите позже",
    "not found": "не найден",
    "found": "есть",
    "NOT FOUND": "НЕ НАЙДЕН",
    "Quit": "Выход",
    "Jobs are still running. Stop them and quit?\nUnfinished downloads resume next time.":
        "Ещё идут задачи. Остановить их и выйти?\nНедокачанное продолжится при следующем запуске.",

    # ---- jobs ----
    "queued": "в очереди",
    "running": "идёт",
    "done": "готово",
    "error": "ошибка",
    "stopped": "остановлено",
    "Command:": "Команда:",
    "→ using cookies from browser: {b}": "→ используются cookies браузера {b}",
    "Could not start {prog}. Make sure it is installed and on PATH.":
        "Не удалось запустить {prog}. Проверьте, что программа установлена и есть в PATH.",
    "ETA {eta}": "ост. {eta}",
    "⚠ Step finished with exit code {code}": "⚠ Шаг завершился с кодом {code}",
    "✖ Could not read cookies from any browser. Close the browser (Chrome/Edge lock their cookie database while "
    "open) or sign in to the site in Firefox.":
        "✖ Не удалось прочитать cookies ни одного браузера. Закройте браузер (Chrome/Edge блокируют базу cookies, "
        "пока открыты) или войдите на сайт в Firefox.",
    "✖ Cookies from these browsers did not help: {list}": "✖ Не помогли cookies браузеров: {list}",
    "✖ No installed browsers found to take cookies from.": "✖ Установленных браузеров для cookies не найдено.",
    "could not read browser cookies": "не удалось прочитать cookies браузера",
    "the site requires sign-in / limited access": "сайт требует вход / ограничил доступ",
    "↻ Error ({reason}). Retrying with cookies from: {b}": "↻ Ошибка ({reason}). Повторяю с cookies из браузера: {b}",
    "✔ Cookies from {b} worked — remembered for this project.": "✔ Cookies браузера {b} подошли — запомнил для проекта.",
    "Error while processing the result: {e}": "Ошибка обработки результата: {e}",
    "Rate-limited by the site (HTTP 429) — try again later": "Сайт ограничил запросы (429) — повторите позже",
    "videos found: {n}": "найдено видео: {n}",
    "new videos: {n}": "новых видео: {n}",
    "new: {n}, with errors (see log)": "новых: {n}, есть ошибки (см. лог)",
    "could not get the video list": "не удалось получить список видео",
    "Download": "Скачивание",
    "Download ({n})": "Скачивание ({n} шт.)",
    "⚠ ffmpeg not found — merging video/audio and embedding subtitles will not work.":
        "⚠ ffmpeg не найден — склейка видео/аудио и вшивание субтитров не сработают.",
    "Boosty video list": "список видео Boosty",
    "No new videos.": "Новых видео нет.",
    "New videos: {n}": "Новых видео: {n}",
    "downloaded: {n}": "скачано видео: {n}",
    " (with errors, see log)": " (были ошибки, см. лог)",
    "Script: {s}": "Скрипт: {s}",
    "No update script is set for this OS (or it was not found). Set it in the project settings or switch the "
    "project to “Download with yt-dnld”.":
        "Скрипт обновления для этой ОС не задан или не найден. Укажите его в настройках проекта или переключите "
        "проект на «Качает программа».",
    "newly downloaded: {n}": "новых скачано: {n}",
    "↻ Trying winget (with --force)…": "↻ Пробую через winget (с --force)…",

    # ---- catalog ----
    "new": "новое",
    "downloaded": "скачано",
    "skipped": "пропущено",
    "Video log — {name}": "Журнал видео — {name}",
    "Search by title or ID": "Поиск по названию или ID",
    "All": "Все",
    "Title": "Название",
    "Date": "Дата",
    "Found": "Найдено",
    "File": "Файл",
    "(title not known yet — it appears after a check)": "(название пока неизвестно — появится после проверки)",
    "total: {t} · downloaded: {d} · new: {n}": "всего: {t} · скачано: {d} · новых: {n}",
    "Open video page": "Открыть страницу видео",
    "Show file": "Показать файл",
    "Skip (don't report as new)": "Пропускать (не считать новым)",
    "Report as new again": "Снова считать новым",

    # ---- check dialog ----
    "<b>New videos: {total}</b> in {with_new} of {n} projects. Titles of all found videos were saved to the "
    "project video logs.":
        "<b>Новых видео: {total}</b> в проектах: {with_new} из {n}. Названия всех найденных видео сохранены в "
        "журналы проектов.",
    "Project / video": "Проект / видео",
    "Note": "Примечание",
    "{name} — new: {n}": "{name} — новых: {n}",
    "the project script will download: {s}": "скачает скрипт проекта: {s}",
    "not set": "не задан",
    "error: {e} (see the job log)": "ошибка: {e} (см. лог задачи)",
    "included in the script run": "войдёт в запуск скрипта",
    "{name} — cannot be checked": "{name} — проверка недоступна",
    "no video URLs; the project script will run: {s}": "нет ссылок на видео; будет запущен скрипт проекта: {s}",
    "Download checked": "Скачать отмеченные",
    "Download all new": "Скачать все новые",
    "Skip checked videos": "Пропускать отмеченные видео",
    "Close": "Закрыть",
    "“Skip” — these videos will no longer be reported as new (undo in the video log).":
        "«Пропускать» — видео больше не будут показываться как новые (можно вернуть в журнале).",

    # ---- import ----
    "Import downloaded projects": "Импорт уже скачанных проектов",
    "Add folders with downloaded channels/playlists. yt-dnld finds URLs, yt-dlp archive files, the file name "
    "template and the update script (also in sub-folders). Review and fix if needed (double-click a row).":
        "Добавьте папки со скачанными каналами/плейлистами. Программа найдёт ссылки, файлы архива yt-dlp, шаблон "
        "имён и скрипт обновления (и во вложенных папках). Проверьте и при необходимости исправьте (двойной щелчок "
        "по строке).",
    "Add folder…": "Добавить папку…",
    "Find projects inside a folder…": "Найти проекты внутри папки…",
    "Remove from list": "Убрать из списка",
    "Name": "Название",
    "Sources / archives": "Источники / архивы",
    "Notes": "Заметки",
    "Import checked": "Импортировать отмеченные",
    "Project folder": "Папка проекта",
    "Folder that contains projects": "Папка, внутри которой лежат проекты",
    "No projects (scripts or yt-dlp archives) found.": "Проектов (скриптов или архивов yt-dlp) не найдено.",
    "none": "нет",
    "archive: {a}": "архив: {a}",
    "Already in yt-dnld.": "Уже есть в программе.",

    # ---- importer notes ----
    "Found .yt-dnld.json — settings were taken from it.": "Найден файл проекта .yt-dnld.json — настройки взяты из него.",
    "Folder rescanned (old project settings replaced with what was found).":
        "Папка пересканирована (старые настройки проекта заменены найденными).",
    "No video URLs found — checking for updates is unavailable until you add a URL (the project script can still "
    "be run).":
        "Ссылок на видео не найдено — проверка обновлений недоступна, пока не добавите ссылку (скрипт проекта "
        "запускать можно).",
    "Host: {hosts}": "Хостинг: {hosts}",
    "The script has custom logic — by default downloads will run through it.":
        "В скрипте есть особая логика — по умолчанию скачивание будет через него.",
    "No yt-dlp archive file found — all videos of the channel will count as new.":
        "Файл архива yt-dlp не найден — все видео канала будут считаться новыми.",

    # ---- project dialog ----
    "Project: {name}": "Проект: {name}",
    "Channel and playlist URLs, one per line: YouTube, Boosty, VK, Rutube, Vimeo, Twitch\nand any other site "
    "supported by yt-dlp.\nhttps://www.youtube.com/@channel\nhttps://www.youtube.com/playlist?list=...\n"
    "https://boosty.to/blog?postsTagsIds=1,2":
        "Ссылки на каналы и плейлисты, по одной на строку: YouTube, Boosty, VK, Rutube, Vimeo, Twitch\nи другие "
        "сайты, которые поддерживает yt-dlp.\nhttps://www.youtube.com/@channel\nhttps://www.youtube.com/playlist?list=...\n"
        "https://boosty.to/блог?postsTagsIds=1,2",
    "URLs:": "Ссылки:",
    "default: folder name": "по умолчанию — имя папки",
    "Name:": "Название:",
    "Browse…": "Обзор…",
    "Project folder:": "Папка проекта:",
    "A separate project for each URL (sub-folders of the chosen folder)":
        "Отдельный проект для каждой ссылки (подпапки внутри выбранной папки)",
    "Start downloading right away": "Сразу начать скачивание",
    "Download with yt-dnld": "Качает программа",
    "Run the project's own script (custom logic)": "Запускать скрипт проекта (своя логика)",
    "Downloading:": "Скачивание:",
    "Windows script:": "Скрипт Windows:",
    "Linux script:": "Скрипт Linux:",
    "e.g. update.ps1": "например update.ps1",
    "e.g. update.sh": "например update.sh",
    "Download options": "Параметры скачивания",
    "(used only by yt-dnld)": "(только для режима «Качает программа»)",
    "Preferred quality (max):": "Желаемое качество (макс.):",
    "Minimum quality:": "Минимальное качество:",
    "Never lower than this. If missing, the nearest higher quality is used; if the video has nothing at this level "
    "or above, the best available (e.g. 480p).":
        "Не ниже этого качества. Если его нет — берётся ближайшее более высокое, а если у видео нет и его — лучшее "
        "из имеющихся (например, 480p).",
    "Container:": "Контейнер:",
    "en,ru — empty for no subtitles": "en,ru — пусто, чтобы не качать субтитры",
    "Subtitles:": "Субтитры:",
    "Embed subtitles": "Вшивать субтитры",
    "Embed thumbnail": "Вшивать обложку",
    "Auto: no cookies; on an error try installed browsers": "Авто: без cookies, при ошибке — из найденных браузеров",
    "Never use cookies": "Никогда не использовать cookies",
    "Always from browser: {b}": "Всегда из браузера: {b}",
    "Cookies:": "Cookies:",
    "Advanced": "Дополнительно",
    "yt-dlp --download-archive file: IDs of downloaded videos, so they are never downloaded twice.":
        "Файл --download-archive yt-dlp: ID скачанных видео, чтобы они не качались повторно.",
    "Archive file:": "Файл архива:",
    "empty — the project folder itself": "пусто — сама папка проекта",
    "Base folder for videos inside the project. New projects don't need it: videos go into a sub-folder named "
    "after the channel or playlist. Imported projects keep their existing folder (e.g. “videos”).":
        "Базовая папка для видео внутри проекта. Новым проектам не нужна: видео складываются в подпапку с именем "
        "канала или плейлиста. Импортированные проекты сохраняют свою папку (например, «videos»).",
    "Video folder:": "Папка с видео:",
    "auto: channel/date - title [id]; playlist/number - title [id]":
        "авто: канал/дата - название [id]; плейлист/номер - название [id]",
    "File name template:": "Шаблон имени:",
    "extra yt-dlp arguments": "дополнительные аргументы yt-dlp",
    "Extra arguments:": "Доп. аргументы:",
    "Note:": "Заметка:",
    "blog / tags": "блог/теги",
    "channel/playlist (via yt-dlp)": "канал/плейлист (через yt-dlp)",
    "not a URL?": "не ссылка?",
    "Choose the project folder.": "Выберите папку проекта.",
    "Add at least one URL.": "Добавьте хотя бы одну ссылку.",
    "Set the update script for the “script” mode.": "Для режима «скрипт» укажите скрипт обновления.",

    # ---- settings ----
    "Language:": "Язык:",
    "Parallel downloads:": "Одновременных скачиваний:",
    "On access errors (bot check, 403/429, age, sign-in) retry with browser cookies":
        "При ошибке доступа (бот-проверка, 403/429, возраст, вход) повторять с cookies из браузера",
    "Browser order:": "Порядок браузеров:",
    "Found on this computer: {list}": "Найдены на этом компьютере: {list}",
    "You must be signed in to the site in that browser. On Windows close Chrome/Edge before downloading — otherwise "
    "their cookies can't be read; Firefox is more reliable.":
        "В браузере нужно быть залогиненным на сайте. Chrome/Edge на Windows лучше закрыть перед скачиванием — "
        "иначе их cookies не читаются; Firefox работает надёжнее.",
    "Quality for new projects:": "Качество для новых проектов:",
    "Subtitles for new projects:": "Субтитры для новых проектов:",
    "yt-dlp command:": "Команда yt-dlp:",
    "The language changes after restarting yt-dnld.": "Язык сменится после перезапуска программы.",
    "No minimum": "Без ограничения",
    "Best": "Лучшее",

    # ---- tray and automatic checks ----
    "Show yt-dnld": "Показать yt-dnld",
    "Pause automatic checks": "Приостановить автопроверки",
    "Settings…": "Настройки…",
    "automatic checks are off": "автопроверки выключены",
    "automatic checks are paused": "автопроверки приостановлены",
    "next check: {t}": "следующая проверка: {t}",
    "downloads wait for {w}": "скачивание ждёт {w}",
    "New videos: {n} — downloading": "Новых видео: {n} — скачиваю",
    "New videos: {n} — downloading at {w}": "Новых видео: {n} — скачаю в {w}",
    "Click to choose what to download.": "Нажмите, чтобы выбрать, что скачать.",
    "Automatic download finished": "Автоскачивание завершено",
    "Downloaded videos: {n}": "Скачано видео: {n}",
    "jobs with errors: {n}": "задач с ошибками: {n}",
    "yt-dnld keeps running in the tray. Right-click the icon to quit.":
        "yt-dnld продолжает работать в трее. Чтобы выйти, щёлкните значок правой кнопкой.",

    # ---- project options ----
    "Download:": "Скачивать:",
    "Video": "Видео",
    "SponsorBlock:": "SponsorBlock:",
    "Off": "Выключено",
    "Mark as chapters": "Отмечать главами",
    "Cut out sponsors, self-promotion and “subscribe” reminders":
        "Вырезать рекламу, самопиар и просьбы подписаться",
    "SponsorBlock (YouTube): segments reported by viewers. Cutting needs ffmpeg.":
        "SponsorBlock (YouTube): фрагменты, отмеченные зрителями. Для вырезания нужен ffmpeg.",
    "YouTube channels also:": "Для каналов YouTube ещё:",
    "Shorts": "Shorts",
    "Past live streams": "Прошедшие трансляции",

    # ---- settings tabs ----
    "General": "Основное",
    "Automatic": "Автоматически",
    "Notifications": "Уведомления",
    "Check for new videos:": "Проверять новые видео:",
    "every hour": "каждый час",
    "every 3 hours": "каждые 3 часа",
    "every 6 hours": "каждые 6 часов",
    "every 12 hours": "каждые 12 часов",
    "once a day": "раз в день",
    "Download new videos automatically:": "Скачивать новые видео автоматически:",
    "No — only notify": "Нет — только уведомлять",
    "Yes, right away": "Да, сразу",
    "Yes, but only during the hours below": "Да, но только в указанные часы",
    "Download hours:": "Часы скачивания:",
    "Videos found outside these hours are downloaded when the window opens. Projects with their own script run "
    "it. Videos marked “skip” are never downloaded.":
        "Видео, найденные вне этих часов, скачаются, когда наступит нужное время. Для проектов со своим скриптом "
        "запускается скрипт. Видео с пометкой «пропускать» не скачиваются.",
    "Closing the window keeps yt-dnld running in the tray": "При закрытии окна yt-dnld остаётся работать в трее",
    "Start yt-dnld (in the tray) when I log in": "Запускать yt-dnld (в трее) при входе в систему",
    "Download hours must look like 01:00-07:00.": "Часы скачивания нужно указать в виде 01:00-07:00.",
    "Could not change autostart: {e}": "Не удалось изменить автозапуск: {e}",
    "Desktop notifications": "Уведомления на рабочем столе",
    "Shown when an automatic check finds new videos and when automatic downloads finish.":
        "Появляются, когда автопроверка находит новые видео и когда заканчивается автоскачивание.",
    "ntfy topic URL:": "Адрес темы ntfy:",
    "Push notifications to your phone with the free ntfy app: subscribe to the same topic there. Pick a "
    "hard-to-guess topic name — anyone who knows it can read it.":
        "Уведомления на телефон через бесплатное приложение ntfy: подпишитесь там на ту же тему. Выберите "
        "трудноугадываемое имя темы — её может читать любой, кто знает имя.",
    "Telegram bot token:": "Токен Telegram-бота:",
    "Telegram chat ID:": "ID чата Telegram:",
    "Create a bot with @BotFather, send it any message, then open "
    "https://api.telegram.org/bot<token>/getUpdates to find your chat ID.":
        "Создайте бота через @BotFather, отправьте ему любое сообщение и откройте "
        "https://api.telegram.org/bot<token>/getUpdates — там будет ID вашего чата.",
    "Send a test notification": "Отправить тестовое уведомление",
    "Test notification: notifications work.": "Тестовое уведомление: уведомления работают.",
    "No notification service is set.": "Не настроен ни один способ уведомлений.",
    "Could not send:": "Не удалось отправить:",
    "Sent. Check your phone.": "Отправлено. Проверьте телефон.",
    "unavailable": "недоступно",
    "unavailable: {n}": "недоступно: {n}",
    "Private or removed videos, they will not be tried again: {list}":
        "Приватные или удалённые видео, больше они запрашиваться не будут: {list}",
    "new videos download automatically": "новые видео скачиваются автоматически",
    # audio
    "Convert to {f}":
        "Конвертация в {f}",
    "audio files made: {n}":
        "создано аудиофайлов: {n}",
    "Download audio ({n})":
        "Скачивание аудио ({n})",
    "Download audio":
        "Скачивание аудио",
    "⚠ ffmpeg not found — it is needed to make audio files.":
        "⚠ ffmpeg не найден — он нужен для создания аудиофайлов.",
    "Already have this audio: {n}":
        "Такое аудио уже есть: {n}",
    "⚠ Video files not found on disk: {n}":
        "⚠ Видеофайлы не найдены на диске: {n}",
    "Selected videos: {n}":
        "Выбрано видео: {n}",
    "Audio":
        "Аудио",
    "Show audio file":
        "Показать аудиофайл",
    "Convert to audio…":
        "Конвертировать в аудио…",
    "Download checked as audio":
        "Скачать отмеченные как аудио",
    "Only the sound of the checked videos, whatever the project setting is. Projects with their own script are left out.":
        "Только звук отмеченных видео, независимо от настройки проекта. Проекты со своим скриптом пропускаются.",
    "Check at least one video (projects with their own script cannot be downloaded as audio).":
        "Отметьте хотя бы одно видео (проекты со своим скриптом нельзя скачать как аудио).",
    "Convert to audio":
        "Конвертация в аудио",
    "Audio format:":
        "Формат аудио:",
    "Audio files are saved to {dir}. The videos stay as they are.":
        "Аудиофайлы сохраняются в {dir}. Видео остаются на месте.",
    "Downloaded videos: {n}. Those that already have this audio are skipped.":
        "Скачано видео: {n}. Те, для которых такое аудио уже есть, пропускаются.",
    "This project has no downloaded videos yet.":
        "В этом проекте пока нет скачанных видео.",
    "{n} videos of this project are already downloaded and will not be downloaded again.\nMake {f} files from them? The videos stay as they are.":
        "Уже скачано видео: {n}. Повторно они скачиваться не будут.\nСделать из них файлы {f}? Видео останутся на месте.",
    "Audio only — for podcasts, lectures and music. Quality and subtitles are ignored.\nVideo + audio file — the audio is made from the downloaded video, nothing is downloaded twice.":
        "Только аудио — для подкастов, лекций и музыки. Качество видео и субтитры не учитываются.\nВидео + аудиофайл — аудио делается из скачанного видео, второй раз ничего не качается.",
    "m4a and opus keep the original YouTube sound without re-encoding; mp3 plays on any device.":
        "m4a и opus сохраняют исходный звук YouTube без перекодирования; mp3 играет на любом устройстве.",
    "Folder for audio files inside the project, with the same sub-folders as for videos.":
        "Папка для аудиофайлов внутри проекта, с такими же подпапками, как у видео.",
    "Audio folder:":
        "Папка для аудио:",
    "Audio only":
        "Только аудио",
    "Video + audio file":
        "Видео + аудиофайл",
}
