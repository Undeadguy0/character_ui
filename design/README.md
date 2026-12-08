# Дневник: design handoff

Direction chosen by the user: **«Дневник»** (2026-12-08). Platforms: **web** (адаптивный, 390–1360 px). Version 1.0.

«Дневник» — тёплое редакторское направление для чата с AI-персонажем Мирой: бумажные поверхности, серифный голос персонажа, новости как газетные вырезки и обязательный штамп «вымысел» на личных историях. Из трёх показанных вариантов выбрано как лучше всего подходящее теме приложения.

## Read in this order

1. `index.html` — карта папки: ссылки на макеты, стайлгайд, компоненты, состояния, FigCraft и токены.
2. `concepts.html` / `concepts.png` — выбранный концепт «Дневник».
3. `STYLEGUIDE.md` — принципы, foundations, 27 компонентов (анатомия, варианты, все состояния, токены, поведение, доступность, do/don't), паттерны, экраны, состояния экранов, motion, контент, адаптив, чек-лист доступности.
4. `components.html` / `components.png` — примитивы: цветовые роли, типографика, кнопки × состояния, поля, чипы, статусы, карточки, навигация, snackbar; светлая и тёмная темы.
5. `states.html` / `states.png` — загрузка, пусто, ошибка, офлайн, длинный текст, список; светлая и тёмная темы.
6. `tokens.json` — все значения (W3C Design Tokens, три уровня: primitive → semantic → component; light и dark — отдельные semantic-группы).
7. `contrast.md` — **220 пар, 0 ошибок**, WCAG 2.2 AA.
8. `tailwind/` — Tailwind v3 config и v4 theme; `tokens.css` — CSS-переменные.
9. `mockups/` — полные статичные макеты «Дневника»: десктоп и телефон, светлая и тёмная темы.
10. `figcraft/` — редактируемые `.figcraft`-доски «Дневника» (десктоп/телефон, светлая/тёмная), компоненты и состояния.

## What is in the folder

```
design/
  index.html                       карта папки и ссылки на всё
  concepts.html / concepts.png     выбранный концепт «Дневник»
  STYLEGUIDE.md                    контракт дизайна
  README.md                        этот файл
  tokens.json / tokens.css         W3C-токены и CSS-переменные
  foundations.md                   сгенерированные таблицы foundations
  contrast.md                      отчёт контраста, 220 пар, 0 ошибок
  components.html / .png           превью компонентов
  states.html / .png               превью состояний экранов
  tailwind/                        tailwind.config.tokens.js, tailwind.theme.css
  source/
    palette.json                   единственный источник правды по цвету/типу/форме
    content.json                   контент для превью и макетов
    concepts.json                  зафиксированный выбранный концепт
    scripts/                       генераторы tokens/contrast/previews
  mockups/                         «Дневник»: desktop/phone × light/dark + index.html
  figcraft/                        редактируемые .figcraft + PNG
  _assets/                         fonts/ (woff2, OFL), fonts.css, gallery.css
  _build/                          build_mockups.py, build_fig.py, common.py
```

## Почему «Дневник»

Из трёх показанных направлений выбрано «Дневник»: тёплая бумага, серифный голос Миры и штамп «вымысел» лучше всего подходят теме личного разговора. Альтернативы («Пульт» и «Спутник») удалены из папки, чтобы handoff оставался однозначным.

## Integration (web)

1. Скопируйте `tokens.css` и папку `tailwind/` в приложение. Подключите `tokens.css` глобально **до** стилей приложения.
2. Тема: `data-theme="light"` или `data-theme="dark"` на `<html>`. Без атрибута работает `prefers-color-scheme: dark`; `color-scheme` уже выставлен в `tokens.css`.
3. Шрифты: подключите Lora, Golos Text и IBM Plex Mono (см. раздел «Fonts»). `tokens.css` уже содержит `--font-heading`, `--font-sans`, `--font-mono`.
4. Используйте токены: `var(--color-primary)`, `var(--color-on-surface)`, `var(--space-lg)`, `var(--radius-md)`, `var(--duration-short4)`, `var(--ease-standard)`. Типографика — классы `.type-body-medium`, `.type-message-body`, `.type-label-small` и т. д.
5. Tailwind: `bg-primary`, `text-on-surface`, `border-outline-variant`, `rounded-md`, `p-lg`, `text-body-medium`, `font-heading`. Для v3 используйте `tailwind/tailwind.config.tokens.js`; для v4 — `tailwind/tailwind.theme.css`.
6. Фокус: `:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }`; не удаляйте фокус.
7. Reduced motion: медиазапрос уже есть в `tokens.css`; не отключайте его.
8. Тёмная тема: проверьте оба режима; тени в тёмной теме слабее, границы важнее.
9. Не редактируйте сгенерированные файлы (`tokens.*`, `contrast.md`, `tailwind/`, `foundations.md`) — меняйте `source/palette.json` и перегенерируйте.

## FigCraft (editable sources)

В `figcraft/` лежит редактируемая реконструкция выбранного направления:

- `desktop-light.figcraft` / `desktop-dark.figcraft` — 4 десктопных состояния (чат + память, новости, стиль, настройки);
- `phone-light.figcraft` / `phone-dark.figcraft` — 6 телефонных экранов (чат, персонаж, память, новости, стиль, настройки);
- `components.figcraft` / `states.figcraft` — системные примитивы и состояния экранов из палитры;
- `*.png` — превью в масштабе 0.5.

Каждый экран — именованный фрейм; сообщения, карточки, панели и поля — отдельные слои. Открыть: `figcraft-cli info figcraft/desktop-light.figcraft`, `figcraft-cli render ... --out ...` или приложение FigCraft. Подробности и список упрощений — в `figcraft/README.md`.

Пересборка:

```bash
python3 _build/build_fig.py
python3 source/scripts/build_previews.py source/palette.json --content source/content.json -o figcraft --backend figcraft
```

`build_fig.py` читает цвета из `source/palette.json` и контент из `source/content.json`; после правки палитры пересоберите доски.

## Fonts

| Family | Role | Weights | Licence | Source |
|---|---|---|---|---|
| **Lora** | заголовки, голос Миры, цитаты | 400, 500, 600 + italic | SIL OFL 1.1 | https://fonts.google.com/specimen/Lora |
| **Golos Text** | интерфейс, тело, метки | 400, 500, 600, 700 | SIL OFL 1.1 | https://fonts.google.com/specimen/Golos+Text |
| **IBM Plex Mono** | время, дельты, числа, URL, ключи | 400, 500, 600 | SIL OFL 1.1 | https://fonts.google.com/specimen/IBM+Plex+Mono |

Локальные woff2 лежат в `_assets/fonts/`, `@font-face` — в `_assets/fonts.css`. Для продакшена скопируйте `fonts/` и `fonts.css` в статику приложения или подключите Google Fonts; сохраните файл лицензии OFL. Все три семейства поддерживают кириллицу.

## Changing a colour or a size

Единственный источник правды — `source/palette.json`. После правки:

```bash
python3 source/scripts/gen_tokens.py source/palette.json -o . --targets tailwind --update-styleguide STYLEGUIDE.md
python3 source/scripts/contrast_check.py source/palette.json -o contrast.md --suggest   # должно быть 0 failures
python3 source/scripts/build_previews.py source/palette.json --content source/content.json -o . --backend html
```

`gen_tokens.py` перезаписывает `tokens.json`, `tokens.css`, `foundations.md`, `tailwind/` и блок Foundations в `STYLEGUIDE.md`. `contrast_check.py` завершится с ошибкой, если хоть одна пара ниже AA; `--suggest` подскажет ближайший проходящий цвет. `build_previews.py` пересобирает `components.*` и `states.*`; копия генератора в `source/scripts` локализована (русские подписи), при замене на версию из скилла подписи снова станут английскими.

## Open questions (Открытые вопросы)

1. **Платформа:** handoff сделан для адаптивного веба. Если нужен нативный клиент, сгенерируйте Compose/SwiftUI/Flutter из того же `palette.json` и сверьте отступы/радиусы с платформенными нормами.
2. **Персонаж:** финальные имя, город, возраст и био Миры. В макетах — Мира, 29, библиотекарь в Калининграде; это вымысел для наполнения.
3. **RSS-источники:** реальные ленты и право на их использование; сейчас ссылки — заглушки.
4. **Оценщик:** Jev или другой провайдер; порог уверенности по умолчанию 0.75; как часто пересчитывать эмоции.
5. **Ключи и приватность:** где хранить API-ключи (localStorage, IndexedDB, secure enclave), как не логировать их, нужна ли синхронизация между устройствами.
6. **Модерация личных историй:** кто и как проверяет, что «вымысел» не превращается в дезинформацию; нужна ли маркировка для пользователя.
7. **Первый запуск:** нужен ли онбординг с настройкой провайдера и выбором города.
8. **Локализация:** только русский или ещё языки; бюджет расширения текста +30 %.
9. **История:** можно ли редактировать/удалять отдельные сообщения; сколько хранить память и журнал настроения.
10. **Уведомления:** нужны ли push/email о новых новостях или изменениях настроения.

## Caveats

- Макеты статичные: HTML/CSS без логики, сети и бэкенда; PNG отрендерены в headless Chromium. Это дизайн-контракт, а не рабочее приложение.
- `components.*` и `states.*` — превью системных примитивов из генератора. Чат-специфичные компоненты (Message, FictionBlock, NewsCard, MoodLog, EmotionPanel и др.) описаны в `STYLEGUIDE.md` и показаны в `mockups/*.png`; в общем листе компонентов их нет.
- Tailwind-конфиги сгенерированы, но не собирались в этом окружении; проверьте сборку в вашем проекте.
- Шрифты не встроены в `tokens.css`; их нужно подключить отдельно. Локальные woff2 — в `_assets/fonts/`.
- Персонаж, биография и тексты новостей вымышлены; ссылки RSS — заглушки. Замените до продакшена.
- Контраст проверен для 220 пар в обеих темах, 0 ошибок. После любой правки палитры перезапускайте `contrast_check.py`.
- FigCraft-версия — редактируемая реконструкция, а не пиксельная копия HTML: бумажная текстура, пунктирная граница блока «вымысел» и точные тени упрощены; шрифты Lora, Golos Text и IBM Plex Mono должны быть установлены.
- В `mockups/` лежат и исходные HTML-доски, и PNG. HTML ссылается на `../_assets/fonts.css`; при переносе одной папки без `_assets` шрифты упадут на системные.
- Код приложения не менялся: весь handoff находится в `design/`.
