# Строгие параметры Psyz0r — сверка 12.12.2026

## Более поздняя поправка: ходьба11:44МСК12.12

После нового отрицательного отзыва b667 заменена на [walking rewrite](WALK_REWRITE_20261212_RU.md),
nativebb72e64b… на28031. Нижеследующая первоначальная матрица описывает кодовую
базу535d429 и утреннюю проверку09:24–09:26; её нельзя целиком переименовать
в проверку нового walking-узла. Актуальные отличия:

- Обычные f/r/up и stock pitch/yaw принадлежат AAS, а не close-item vector.
- Watchdog: фактический прогресс32u/1800мс независимо от selector swap и близости
  доступного предмета; общий hold-бюджет боя/ожидания4000мс.
- Recovery: однократное освобождение подтверждённой item/lease, ban8000мс для
  физического упора и3000мс V2-navigation handback. Higher-priority combat/training
  guards остаются, raw-stock команда принудительно поверх них не восстанавливается.
- Lease/completion проверяют VM/state и известный52-byte semantic prefix;
  goal padding не является признаком владения. Watch видит item top при selector−1/000.
- Значения Strafe1/Spin1 больше не допускают экспериментальную банковскую
  распрыжку/Spin в обычной ходьбе: теперь нужны явные пустые LAB-пробы.
  Числа1800мс/240°/с и950мс/20с ниже сохранены для этих probe-реализаций.
- Прежний callback-distance watchdog4.5с/исключение80u и blind approach112u
  больше не являются механизмом обычного движения.
- Trusted native clock500мс не зависит от debug-флага, FF policy62.5% неизменна.

Полные проверки, профиль private probe и его **coverage gap**, actual source
hashes и сохранение остальных правил: [новая квитанция](training/WALK_REWRITE_20261212.json).
Ссылки на строки V2 ниже — исторические ссылки первоначальной матрицы; текущие
entry points и новые helpers указаны в [walking report](WALK_REWRITE_20261212_RU.md).

## Первоначальная матрица утренней сверки

Это справочник требований, чисел и фактических ограничений текущего кода, а не
объявление готовности всех навыков. Локальная кодовая база при сверке:
`535d429d155bf48dadfa7c1a505ace6dd2e75580`.

Статусы в таблицах:

- **Код** — ветка реализована; применяется только при её условиях и флагах.
- **Требование** — правило владельца; наличие текста не доказывает исполнение.
- **Открыто** — сенсор, исполнение, калибровка или игровая приёмка не подтверждены.
- **Неактивно/история** — старое правило либо локальная модель, которую нельзя
  выдавать за текущую серверную политику.

Числа весов ниже — **баллы политики, а не проценты вероятности**. Координатные
дистанции указаны в игровых units, скорость — units/с (UPS), углы — в градусах.
Границы `<`, `<=`, `>` и `>=` сохранены по коду.

## Свежая операционная проверка 12.12

Проверка **12.12.2026, 09:24 МСК** (`06:24:01 UTC`): BIG HvB
`152.228.120.208:28031`, `status=room_ready`, PID `1386170`.
Отображаемая native-библиотека:
`b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a`.
`nativeReady=true`, `trainingMode=false`, display `v2.0.8`.

| Проверенный параметр | Значение |
|---|---:|
| `qlx_psyzV2` | 1 |
| `qlx_psyzPreAlpha` | 0 |
| `qlx_psyzControlMode` | 3 |
| `qlx_psyzV2Lab` | 0 |
| `qlx_psyzV2JumpMask` | 31 |
| `qlx_psyzV2Strafe` / `qlx_psyzV2Spin` | 1 / 1 |
| `qlx_psyzSpawnTraining` | 0 |
| `qlx_psyzForfeitEnabled` | 1 |
| `timelimit` / `fraglimit` | 10 минут / 0 |
| `g_speed` / `g_gravity` | 320 / 800 |
| `sv_idleExit` | 0 |

`sv_idleExit=0` — **операционный параметр доступности**: предотвращает
автоматическое завершение пустой комнаты. Это не правило боевой логики.
В предшествующей операторской диагностике был выход по `idleExit=120`;
после восстановления проверено значение 0. Игровые параметры этим действием
не менялись, inode базы сохранён, 21 другой работавший engine остался без
изменений. Восстановление ограничено 28031; BvB28030 и HvB28032 этим этапом
не восстанавливались.

Локальная квитанция: [ROOM_PREPARATION.json](../out/week-review-20261212/ROOM_PREPARATION.json).
Она находится в игнорируемом `out/`, **не входит в Git** и не будет доступна
читателю одного публичного репозитория. Сводные значения приведены выше;
секретные значения в документ не перенесены.

Эта проверка подтверждает загрузку библиотеки, доступность и перечисленные
флаги. Она не доказывает успешность маршрутов, заданную точность или достижение
FF-условий с человеком. Численные константы политик ниже проверены чтением
источников; включённый live-флаг сам по себе не подтверждает каждую константу.

Дополнительная сверка **09:26 МСК** (`06:26:13 UTC`) зафиксировала загрузку
`pracc_psyz_forfeit`, `pracc_psyz_training`, `pracc_psyz_character_voice`,
`psyz_chat` и identity-плагина. Проверены `TestInstance=1`, `V2=1`,
`PreAlpha=0`, `JumpMask=31`, `Lab=0`, `Strafe=1`, `Spin=1`, `SpawnTraining=0`,
`ForfeitEnabled=1`, `g_speed=320`, `g_gravity=800`, `timelimit=10`,
`fraglimit=0`, `sv_idleExit=0`. Контрольные суммы файлов текущего каталога
плагинов сопоставлены с прочитанными локальными источниками:

| Файл текущего каталога | SHA256 | Результат сопоставления |
|---|---|---|
| `pracc_psyz_forfeit.py` | `ea3b46f222a50052444f2dd6266fc0116e995c95f17ce58cf5757f67e316fcca` | Совпадает с декабрьским FF snapshot |
| `psyz_ff_policy.py` | `002e8104e2abb7432ba411ac0390ab1797a1f05ab842e6dabdfef60d96a0224d` | Совпадает с декабрьским FF snapshot |
| `psyz_ff_pickups.py` | `89c44aeae4e95d4e8b39de3684f476be835e121901eab86fbb1ff39d16db0339` | Совпадает с декабрьским FF snapshot |
| `psyz_chat.py` | `bfbebe8e708308cb41b8aee6ffb77f30326f19580442868c5350df2c4a1dcf9a` | Совпадает с декабрьским FF/chat snapshot |
| `psyz_training_policy.py` | `670d49220889a4bff7a251d9bc7218bd185037f56cb33e146bfdc6839a5b88fa` | Совпадает с декабрьским training snapshot |
| `pracc_psyz_character_voice.py` | `fecd14e69bb03a6a6b3db0948b7e1d7145400b1b4aa255b63c53209e091d79da` | Совпадает с декабрьским voice snapshot |
| `pracc_psyz_training.py` | `5740c5e9f3b8b0cc3f366a774b0f7564c24cf0fbefdc11bb3b8fdd2deb1af4e9` | Побайтно совпадает с результатом фактического operator transform; изменён native SHA pin, политика прежняя |
| `pracc_psyz_identity.py` | `f471f7a20a3a774d42b2259a1e2216ccf1930dc89ba2977e7e6d5f5fab51fcfd` | Побайтно совпадает с результатом фактического operator transform; display `v2.0.8` также проверен отдельно |

Квитанции: [LIVE_SOURCE_VERIFICATION.json](../out/week-review-20261212/LIVE_SOURCE_VERIFICATION.json)
и [LIVE_METADATA_TRANSFORM_VERIFIED.json](../out/week-review-20261212/LIVE_METADATA_TRANSFORM_VERIFIED.json).
Вторая повторяет **именно фактический** [operator patch_plugins](../tools/deploy_movement_candidate.py#L212)
из проверенного before-baseline с новым native SHA `b667…` и подтверждает оба
выходных SHA. SHA256 исходника этого оператора:
`c3c02b59ed191590c0f7123fd720dfa6e696b6fd69e0bea4b6b8eda31fa58ab3`.
Локальная builder-копия identity с SHA `b5ac…` — другой, непроизводственный
вариант payload, а не источник установленного identity. Расхождение с ней
**разрешено операторским преобразованием**, не оставлено как доказательство
изменённой политики. Before-baseline не копируется и не публикуется здесь.

Пути квитанций локальные, **не в Git**. Совпадение источников поддерживает численные
условия FF/training/chat/voice в таблицах; оно не доказывает, что eligibility
естественно достигнуто и действие принято в конкретном матче.

Историческая установка движения 10.12 описана отдельно:
[MOVEMENT_FIX_20261210.json](training/MOVEMENT_FIX_20261210.json).
SHA канонического V2 header:
`4dd99e8d0a1a10ea8d68cdaf876da875d9143c3f519049ae58faa315afdb543f`.

## Неизменные ограничения и порядок разработки

| Область | Строгое правило | Статус / источник |
|---|---|---|
| Информация | Не читать скрытые координаты живого противника. Зрительные/звуковые наблюдения, память и оценка не должны подменяться WH | **Требование**: [README](../README.md#L64), [V2-F03](V2_0_0_RED_RJ_INSTRUCTION_RU.md#L20) |
| Точный стек и часы | В вводе 26.11 отдельно разрешены точные HP/armor тренировочного соперника и item clocks. Разрешение не доказывает наличие постоянного игрового сенсора | **Требование / открыто**: [различие каналов знания](PROJECT_CONSOLIDATION_20261201_RU.md#L96). Точный исходный resume сохранён только в [старом локальном worktree](../../PsyZ0r-bot/v2/docs/V2_RESUME_20261126_RU.md#L10), не в этом Git checkout |
| Модель | Реализуем правила, состояния и сценарии; не объявляем их подключённым самообучением/нейросетью | **Код / ограничение заявления**: [README](../README.md#L60) |
| Физика | Обычные usercmd, cooldown, реальные выстрелы, урон и self-damage. Нельзя выдавать бесплатный импульс или телепортацию за RJ | **Код / требование**: [V2](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L1), [начальная LAB-фикстура](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L279) |
| Жизненный цикл | Сохранять штатного бота, не кикать/приглашать людей вместо реализации поведения. Реальный FF и выход — разные подтверждаемые события | **Требование / код**: [AGENTS](../AGENTS.md), декабрьская FF-цепочка ниже |
| Изоляция | V2 требует `V2=1`, `TestInstance=1`, `bloodrun`; training-порт либо LAB с дополнительным `V2Lab=1` | **Код**: [Psyz_V2Enabled](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L28) |
| Transport-порты | Training aliases: 27961/28031/28032; LAB aliases: 27962/28030. Старые FIN aliases не означают разрешение вернуть выведенные комнаты | **Код / операционная граница**: [transport predicates](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_transport_ports.h#L4), [AGENTS](../AGENTS.md) |
| Сильный профиль | Сначала сильная проверенная база, затем ослабление и калибровка. Пять уровней не равны измеренным диапазонам Elo | **Требование / открыто**: [пункт 16](PROJECT_CONSOLIDATION_20261201_RU.md#L88) |
| Проверка навыка | Файл и функция → изменение кода → таймкод демки → результат. Три реальные дуэли → отзыв и микроисправления → повтор изменённых эпизодов | **Требование**: [owner test](F01C_OWNER_TEST_20261201_RU.md), [приёмка](PROJECT_CONSOLIDATION_20261201_RU.md#L102) |
| Работа по этапам | Закончить текущий согласованный этап; новые требования не превращать молча в реализованные функции. Код/проверки/документация/реальный коммит; публикация по действующему разрешению, без секретов, демок, бинарников и чужих sources/assets | **Требование**: [AGENTS](../AGENTS.md) |

Старое [README](../README.md#L64) говорит, что точные HP противника не
предназначены для логики; более поздний ввод отдельно разрешает этот канал для
тренировочного бота. Это зафиксированное расхождение, а не разрешение на скрытые
координаты. В текущем native Finish стек противника снимается после
подтверждённого hit, а не доказан как постоянно обновляемый сенсор:
[Psyz_Finish087Hit](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087.h#L13).

## Стек, оружие и выбор предметов

| Правило | Значения | Статус / источник |
|---|---|---|
| Боевая готовность | HP >=100, armor >=100, >=2 пригодных оружия из RL/LG/RG | **Код**: [Psyz_V2Ready](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L38) |
| Резервы готовности | RL >=3, LG >=40, RG >=3. Остальные резервы: PG20, SG3, MG30, GL2 | **Код**: [Psyz_Reserve / Psyz_TrinityReady](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_loadout.h#L4) |
| Предпочтительный стек | 100/150 — желаемый стек; фактический Ready-порог 100/100 | **Требование против численного gate**: [V2-F02](V2_0_0_RED_RJ_INSTRUCTION_RU.md#L19) |
| Прямое давление | Свежий контакт <=700мс, атака, turn <=12°; при HP<100, armor<100, <2 основных пушек либо худшей сумме HP+armor ограничить forward до32 | **Код**: [Psyz_Finish087Command](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087.h#L34). Это не полный контроллер безопасного отхода |
| MH weight | HP>=190:0; HP<80:350; HP<150:285; иначе170 | **Код, баллы**: [Psyz_V2Weight](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L49) |
| RA / YA weights | RA: armor>=190→0, <100→310, иначе220. YA: armor>=150→0, <100→260, иначе135 | **Код, баллы**: [Psyz_V2Weight](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L50) |
| HP / мелочь | Обычный HP: HP>=100→0, <60→330, иначе210. Шарды/малые HP запрещены в бою; вне боя допускаются при Ready либо HP<70. Шард18 при armor<190; малая HP24 при HP<100 | **Код, баллы**: [Psyz_V2Weight](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L48) |
| Недостающие пушки | Основные:230 при HP<50, иначе335 при <2 готовых, иначе235; SG155, PG120, GL55. Недобор резерва существующей пушки150 | **Код, баллы**: [Psyz_V2Weight](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L56) |
| Патроны | Ниже резерва:125 для RL/LG/RG, иначе65; ниже двойного резерва:35; ненужные/чужие пушки:0 | **Код, баллы**: [Psyz_AmmoNeed](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_loadout.h#L12) |
| Оценка пути | `D/300 + abs(dz)/250` секунд | **Код, оценка, не гарантия ETA**: [Psyz_V2Goal](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L188) |
| Ожидание предмета | Отсутствующий major допускается до `travel+2.5с`; при HP<60 — `travel+0.5с`. Долгое ожидание малых предметов исключается | **Код**: [Psyz_V2Goal](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L189) |
| Score кандидата | weight−26×travel−35×положительное ожидание; +180 Red/RJ при armor<100; +200 после TP; +80 доступному предмету при distance<112 и abs(dz)<40; +30 текущей цели первые750мс | **Код, баллы**: [Psyz_V2Goal](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L192) |
| Red lock | 12000мс; уступает HP<80, armor>=190, свежему урону750мс, ban и недостижимому таймеру | **Код**: [Psyz_V2Goal](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L170) |
| Обычный progress | Улучшение дистанции более20 units обновляет watchdog. После >4500мс без прогресса — ban8000мс **при distance>80 либо отсутствующем предмете** | **Код, условный watchdog**: [Psyz_V2Goal](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L214). Не обещает отсутствие любого застревания |
| Ближний подбор | Distance<112, abs(dz)<40, предмет доступен, боя нет; сохраняется входной yaw | **Код**: [Psyz_V2Move](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L486) |

## RA, RJ, TP и лабораторные пробы

| Правило | Строгие границы | Статус / источник |
|---|---|---|
| Новый RJ | Только вне боя; HP>=95, RL и ammo>0; нет cooldown/свежего урона750мс; разрешённый бит маски; старт ближе650 units, abs(dz)<48 | **Код**: [Psyz_V2NearestJump](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L84), [combat gate](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L181) |
| Принятый RJ | Один stock attack сам по себе не отменяет уже принятый подход; свежий урон до отрыва отменяет | **Код**: [Psyz_V2JumpMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L298) |
| Маска | Пять presets, `mask & 31`; наличие plasma-кандидатов не означает готовый plasma-controller | **Код / открыто для plasma**: [Psyz_V2JumpMask](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L83) |
| Подготовка | До runup <=28 units; затем фактический RL, `weaponTime<=0`, земля и горизонтальная скорость <=35 | **Код**: [Psyz_V2JumpMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L301) |
| Разбег | Remaining∈(−28,10), abs(lateral)<24, скорость>85% preset. Провал при remaining<−28, lateral>60 либо >2000мс | **Код**: [Psyz_V2JumpMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L319) |
| Таймауты | Проверка6500мс использует `jump_since`, **сбрасываемый между фазами**. Это не общий предел всей попытки. Полёт отдельно <=2800мс; HP<45/no ammo — прекращение | **Код**: [phase guard](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L297), [phase resets](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L304), [flight deadline](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L342) |
| Выстрел / траектория | Один штатный RL shot; preset0 опережает записанный EV_FIRE на25мс; flight lookup использует elapsed+75мс; финальный подход начинается за100мс до конца preset | **Код**: [Psyz_V2JumpMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L325) |
| Урон в попытке | До отрыва свежий урон отменяет маршрут; после отрыва generic stack loss не отменяет ожидаемый self-damage flight | **Код / сенсорное ограничение**: [Psyz_V2Move](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L430). По одному stack loss нельзя различить self-damage и чужой урон в полёте |
| Подтверждение успеха | Только собственный pickup целевого entity. Высота, касание района, другой предмет и чужой подбор не равны успеху | **Код / требование**: [Psyz_V2Pickup](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L588), [V2-F01](V2_0_0_RED_RJ_INSTRUCTION_RU.md#L18) |
| Повтор | Провал: ban конкретного preset8000мс и cooldown500мс. Успех: cooldown7000мс | **Код**: [Psyz_V2JumpEnd](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L257) |
| TP budget | Общий16000мс; HP>=80; target available/успевающий появиться; watchdog >2000мс без улучшения более4 units. Провал — banRA4000мс | **Код**: [Psyz_V2TPMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L345), [Psyz_V2TPEnd](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L113) |
| TP points | Обычная точка: XY<18, abs(dz)<32. Jump link: distance<28, земля, speed>=280 | **Код**: [Psyz_V2TPMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L352) |
| TP view / торможение | View240°/с; отдельный timestamp, clamp dt0..100мс. При снижении >48 units и distance<70 magnitude45; финальный подход distance<35 использует magnitude>=40 | **Код**: [Psyz_V2TPMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L365) |
| Распознавание TP exit | Перемещение>256 units, x∈(−640,−480), y>200, z>500; Red priority4000мс | **Код, map-specific heuristic**: [Psyz_V2Move](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L436) |
| LAB gate | Пустая от людей LAB + явный opt-in. Эти пробы не разрешены обычной HvB-комнате | **Код**: [Psyz_V2LabEmpty](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L265) |
| Probe диапазоны | Jump1..5, Move1..3, forced Spin1, Combat1..2 | **Код**: [Jump probe](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L279), [Move probe](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L444), [Combat probe](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2_lab_probes.h#L7) |
| Контролируемый setup | RJ fixture125HP/100armor/RL20; Combat fixture200HP/150armor против200HP/0armor, дистанции350/70, budget4500мс, seed shot после100мс | **Код, только LAB initial state**: [RJ setup](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L285), [combat setup](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2_lab_probes.h#L23) |

## Strafe, физика команд, Spin и боевые RG-прыжки

| Правило | Числа и исключения | Статус / источник |
|---|---|---|
| Corridor acquisition | <=60 units от bank point; длина>=165; abs(dz)<=16; yaw<=12°; промежуточный yaw<=10°. Вход forward>=90, abs(right)<=50, земля, вне боя | **Код, ограниченный банк коридоров**: [Psyz_V2StraightCorridor](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L383), [acquisition](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L495) |
| Burst / beat | 1800мс; beat фиксирован на весь burst. Собственный diagonal/yaw не считается новой stock-командой; yaw identity tolerance0.1° | **Код**: [continuation](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L498) |
| Отмена | Свежие stock stop/turn возвращают управление. Прекращение при курсе>22°, phase>1 и speed<160, ideal view за пределами50°; combat/death/disabled также прекращают burst | **Код**: [continuation](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L500) |
| Первый прыжок | При speed<300 начать circle; переход после375мс либо speed>=340. В воздухе up=0 | **Код**: [phase transition](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L510) |
| Yaw / dt | Навигационный yaw<=240°/с; duplicate timestamp — нулевой budget; gap>100мс закрывает старый burst и использует новый начальный25мс budget | **Код**: [Psyz_V2Move](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L427), [view slew](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L524) |
| Модель ускорения | Wishspeed320; ground friction6, acceleration10; air projection `320−320*dt/1000`, в том числе при speed320 | **Кодовая модель**: [Circle/AirYaw](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L243). Текущий live `g_speed=320` указан в операционном блоке; параметры модели не доказывают совпадение каждой детали retail physics |
| CmdScale | Собственный max horizontal axis127; jump up≈round(H/√2), clamp90..127. Это положительный jump input, не аналоговая высота прыжка | **Код**: [reprojection / takeoff](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L527) |
| Ground RG | Только земля, actual RG=7 и selected RG=7, up>0, атака **либо** weaponTime>0 со свежим combat700мс. Accepted RJ/TP приоритетны; airborne/velocity не меняются | **Код**: [Psyz_V2RailGroundCombat](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L411) |
| Ограничение RG gate | Stock AAS jump во время RG-атаки без reachability sensor неотличим от лишнего боевого hop. Нет постоянного запрета навигационных прыжков после боевого окна | **Открыто / ограничение**: [movement report](MOVEMENT_FIX_20261210_RU.md) |
| Spin | Отдельный шаблон950мс/360°, cooldown20000мс. Обычный старт: speed>360, target>400 units либо нет target, осталось>950мс strafe; forced LAB speed>250 | **Код**: [Psyz_V2Spin](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L548) |
| Spin physics | Единый scale трёх осей; jump threshold10 сохраняется, в том числе для маленьких up9/10. Навигационный cap240°/с **не применяется** к самому шаблону360 | **Код**: [Spin reprojection](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L571) |
| Граница доказательства | Последовательные unit/model-тесты и startup smoke не заменяют измерение скорости и углов в настоящей дуэли | **Открыто для игровой приёмки**: [movement receipt](training/MOVEMENT_FIX_20261210.json), [owner test](F01C_OWNER_TEST_20261201_RU.md) |

Для физической интерпретации использован первичный классический Quake III
reference: [PM_Accelerate](../../Project_Psyz0r_bot/references/quake3-source/code/game/bg_pmove.c#L240),
[PM_CmdScale](../../Project_Psyz0r_bot/references/quake3-source/code/game/bg_pmove.c#L290),
[PM_CheckJump](../../Project_Psyz0r_bot/references/quake3-source/code/game/bg_pmove.c#L359).
Это внешняя локальная reference-копия, **не публикуемая с кодом проекта**;
она не означает, что весь retail Quake Live engine идентичен этому исходнику.
Нормальная физика, self-damage и реальный pickup требуют собственного игрового
подтверждения на установленном движке.

## Выбор оружия, добивание и наводка

| Правило | Значения | Статус / источник |
|---|---|---|
| Допустимое решение Finish | Атака; direct-hit snapshot возрастом0..100мс; turn0..8°; реальные оружия/патроны | **Код**: [Psyz_FinishV2Choose](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087_policy.h#L52) |
| Порядок ролей | Gauntlet revenge: distance<=56, effectiveHP<=50, ownHP>=80. Затем SG<150; RL150<=d<260 при HP>=90; LG→RG finish при effectiveHP<=80 и d>=450; LG192..700 при HP>=45/ammo>=12; RG>700 | **Код**: [gauntlet](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087_policy.h#L23), [V2 roles](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087_policy.h#L60). Пересечения разрешаются порядком веток; диапазон LG не отменяет предшествующую RL-ветку |
| Effective stack | `health + min(armor, 2*health)` | **Код**: [policy](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087_policy.h#L60) |
| Fallback Finish087 | LG→RG при d>=260/effectiveHP<=80/ownHP>=45; LG→RL при150<=d<=280/effectiveHP<=100/ownHP>=90; close SG при d<150/effectiveHP<=80; LG192..700/ammo>=12 | **Код, только если более ранние V2-ветки не выбрали роль**: [fallback policy](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087_policy.h#L26) |
| Смена оружия | Lease `weaponTime+600`, clamp800..2200мс; удержание500мс после engine ACK; новый target/невалидный clock/ammo отменяют lease | **Код**: [Psyz_Finish087Command](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087.h#L41) |
| Gauntlet revenge | Native: любой подтверждённый gauntlet hit запускает15000мс revenge. Chat: накопленные>=50 damage. Это разные реализации | **Код против полного owner-требования**: [Psyz_Finish087Hit](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087.h#L17), [chat handler](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L365) |
| Aim gate | При PreAlpha=0 HumanizeAim не вызывается. Наличие его cvars не означает активное ограничение accuracy | **Код; свежий live PreAlpha=0**: [Psyz_PreAlphaMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_prealpha.h#L543), [Psyz_HumanizeAim](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_prealpha.h#L76) |
| Accuracy / Elo | Не назначать произвольные проценты, рейтинг или частоту респауна. Точность/Elo этим этапом движения не менялись | **Требование / открыто**: [consolidation](PROJECT_CONSOLIDATION_20261201_RU.md#L96), [movement report](MOVEMENT_FIX_20261210_RU.md#L9) |

## Действующая декабрьская FF-политика

Числа в этом разделе прочитаны из локального декабрьского snapshot кода,
побайтно сопоставленного с файлами текущего каталога плагинов в09:26 МСК.
Они не выведены только из значения `ForfeitEnabled=1`. Ссылки `../../SERVER_WORK_...`
работают только в полной локальной раскладке папок и **не входят в Git**.

| FF | Строгое условие | Статус / источник |
|---|---|---|
| Вероятность | **62.5%**, один random draw; не reroll каждый tick | **Код snapshot**: [PROBABILITY](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_policy.py#L4), [OneRoll](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_policy.py#L54) |
| Время / счёт | elapsed240000..360000мс включительно; bot_score==0; human_score7..10 включительно | **Код snapshot**: [eligibility](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_policy.py#L26) |
| Урон | bot_damage>0; human_damage составляет130..150% bot_damage включительно. Урон всего текущего матча, не accuracy/одна пушка. Нулевой знаменатель запрещает решение | **Код snapshot**: [damage condition](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_policy.py#L30) |
| Контроль | Полные60000мс наблюдения; за последние60000мс бот не взял RA/MH, человек взял>=1 RA/MH. YA не считается major этого правила | **Код snapshot**: [control condition](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_policy.py#L35), [MAJORS](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_pickups.py#L11) |
| Gates | Только28031, одна подтверждённая пара bot+human, IN_PROGRESS, ForfeitEnabled1, bot_minplayers0, sv_paused0, g_allowForfeit1 | **Код snapshot / условно активируемо**: [pair](../../SERVER_WORK_20261210/bot-ff-damage/candidate/pracc_psyz_forfeit.py#L63), [snapshot](../../SERVER_WORK_20261210/bot-ff-damage/candidate/pracc_psyz_forfeit.py#L163) |
| Сенсоры | Clock delta<=1500мс; freshness<=2с. Пауза/rotation/gap/сброс счётчика требуют новой проверки часов и покрытия. Пропущенные pickup не считать нулём | **Код snapshot**: [clock/snapshot](../../SERVER_WORK_20261210/bot-ff-damage/candidate/pracc_psyz_forfeit.py#L152), [NativeCursor](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_ff_pickups.py#L46) |
| Исполнение | Poll1с; одна реплика/короткий голос; delay1.05с, повторная проверка; один native `forfeit`. Кик не заменяет результат | **Код snapshot**: [poll/execute](../../SERVER_WORK_20261210/bot-ff-damage/candidate/pracc_psyz_forfeit.py#L198) |
| Уход | Только после native MATCH_REPORT с ABORTED=false; delay0.25с; повторная проверка того же bot identity/connection/match. Людей не кикать | **Код snapshot**: [leave_after_result](../../SERVER_WORK_20261210/bot-ff-damage/candidate/pracc_psyz_forfeit.py#L248) |
| Граница приёмки | Успех native forfeit/result transport в ограниченной пробе не равен естественному достижению всех условий в дуэли с человеком | **Открыто для owner acceptance**: [декабрьский локальный отчёт](../../SERVER_WORK_20261210/bot-ff-damage/REPORT_RU.md) |

## Training, чат, голос и версия

Здесь тоже используются внешние локальные декабрьские snapshots. Training
metadata pin обновлён фактическим operator transform, а сама политика не
изменилась; оба metadata SHA и воспроизводимое преобразование указаны в
операционном блоке.
Наличие snapshots не является разрешением копировать все серверные sources
в репозиторий.

| Правило | Числа и смысл | Статус / источник |
|---|---|---|
| Training activation | `!training on/off/status`; aliases `!traning`, `!traning_mode`; без аргумента — toggle. Только28031, Blood Run, одна связанная пара; при countdown включение отклоняется | **Код snapshot; свежий live mode=false**: [command](../../SERVER_WORK_20261210/bot-spawn-training/overlay/pracc_psyz_training.py#L75) |
| Training readiness | Нужны native readiness/version, текущие bot slot, owner identity и epoch; проверяется actual roster ровно1human+1bot. BvB не активирует режим | **Код snapshot**: [Psyz_TrainingRequested](../../SERVER_WORK_20261210/bot-spawn-training/candidate-native/psyz_spawn_training.h#L15) |
| Training эффект | Spawn hold1250мс; own attack/incoming damage — movement hold750мс; урон bot→human85%, округление к ближайшему, положительный минимум1 | **Код snapshot**: [damage/command](../../SERVER_WORK_20261210/bot-spawn-training/candidate-native/psyz_spawn_training.h#L37), [hold policy](../../SERVER_WORK_20261210/bot-spawn-training/candidate-native/psyz_spawn_training_policy.h#L20) |
| Training границы | Не меняет aim/view/velocity, не является ускорителем движения. На время режима FF выключен, после off восстанавливается. Overlay применяется после V2, до ClientThink | **Код snapshot**: [enable/disable](../../SERVER_WORK_20261210/bot-spawn-training/overlay/pracc_psyz_training.py#L104), [native command](../../SERVER_WORK_20261210/bot-spawn-training/candidate-native/psyz_spawn_training.h#L54), [ordering](../../SERVER_WORK_20261210/bot-spawn-training/build-candidate/source/psyz_control_lab.h#L49) |
| Respawn input | При смерти training подаёт attack, не `+forward`, и не переписывает respawnTime. Это не гарантия другого будущего spawn | **Код snapshot / ограничение**: [native command](../../SERVER_WORK_20261210/bot-spawn-training/candidate-native/psyz_spawn_training.h#L65) |
| Предложение training | Один раз за матч: bot_score>=5, преимущество>=5 и streak>=2. Не требуется именно10:0 | **Код snapshot**: [OfferTracker](../../SERVER_WORK_20261210/bot-spawn-training/overlay/psyz_training_policy.py#L36) |
| Обычный чат | Cooldown12с и запрет повторной строки; `force=True` обходит этот cooldown. Topic-дедупликация действует отдельно | **Код snapshot**: [say](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L236) |
| Диалог / spam | Reply cooldown8с; follow-up<=45с; >=4 сообщения за8с — spam. Комментарий про4с устарел | **Код snapshot**: [handle_chat](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L285) |
| Редкие реплики | Period180с ×35%; promo каждый третий bot frag, interval>=180с ×35%. Эти35% не FF | **Код snapshot**: [periodic](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L263), [death](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L378) |
| Rocket-реплика | Подтверждённое одиночное событие80..100 damage включительно, дедуп event ID. Наличие handler не доказывает подключённый native per-hit bridge | **Handler есть / источник события открыт**: [rocket_event](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L317) |
| Голос | <=2 за матч, cooldown120с; специальные headshot/combo/tilt дополнительно35%; без подтверждённого контекста/при занятости audio не отправлять | **Код snapshot / клиентская слышимость отдельно**: [voice gate](../../SERVER_WORK_20261210/bot-spawn-training/overlay/pracc_psyz_character_voice.py#L178) |
| Версия / имя | Display v2.0.8, canonical engine name без version suffix; версия — clan/chat metadata, распознавание native по точному очищенному имени | **Код / свежий display и operator-transform SHA verified**: [metadata transform](../tools/deploy_movement_candidate.py#L212), [квитанция](../out/week-review-20261212/LIVE_METADATA_TRANSFORM_VERIFIED.json), [native name gate](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_prealpha.h#L5) |
| Значение версии | v2.0.8 — назначенная владельцем метка установленной тестовой базы; она не объявляет завершённую 2.0, новое обучение или одинаковое поведение со stock Xaero | **Ограничение заявления**: [локальный version report](../../SERVER_WORK_20261210/bot-version-v208/REPORT_RU.md), [movement receipt](training/MOVEMENT_FIX_20261210.json) |

## Данные из демок и запрет выдуманного ввода

| Правило | Строгая граница | Статус / источник |
|---|---|---|
| ABI экспорта | Protocol91, UDT1.3.1, точный DLL SHA и playerState ABI492 bytes. Одной строки версии недостаточно; несовпадение блокирует экспорт команд | **Код fail-closed**: [validate_command_abi](../tools/extract_movement.py#L42) |
| Доступные поля | commandTime, forwardmove, rightmove, upmove из записанных playerState snapshots | **Код / наблюдаемые game command components**: [decode/export](../tools/extract_movement.py#L52) |
| Недоступные поля | Полный usercmd, buttons, raw mouse delta и OS keys не восстановлены; значения сохраняются null/false, а не придумываются | **Ограничение доказательств**: [export fields](../tools/extract_movement.py#L61), [summary](../tools/extract_movement.py#L239) |
| Источник движения | Не выдавать POV angles/траекторию или fwd/right/up за буквальное физическое WASD/мышь. Имя файла не подтверждает bot POV | **Требование / ограничение**: [movement extractor](../tools/extract_movement.py#L52), [match review](BOT_MATCH_REVIEW_20261210_RU.md) |
| Сохранность | Оригинал демки не изменять; before/after SHA проверяются. Короткие, неполные записи и неизвестные значения не выбрасывать и не заменять нулями | **Код / требование**: [extractor](../tools/extract_movement.py#L228), [consolidation](PROJECT_CONSOLIDATION_20261201_RU.md) |

## Обязательные навыки владельца, которые нельзя подменять одними числами

Полный перечень16 ситуаций и семантическая связь со старыми ID сохранены в
[consolidation](PROJECT_CONSOLIDATION_20261201_RU.md#L68). Состояние исполнения
должно подтверждаться отдельно для каждого случая.

| Ситуация | Жёсткое условие владельца | Граница текущей реализации |
|---|---|---|
| Движение | Убрать дёрганье, сохранить удачные360; проверить остановку, первый strafe и RJ | Исправлены конкретные причины; игровой результат требует таймкодов и повторной проверки |
| RA / MH | Иметь осмысленную цель и маршрут к major; не путать высоту с pickup; при выгоде задержать подбор ради урона | Цели/таймеры/RJ/TP частично реализованы. Отдельный безопасный delayed-pickup state не принят |
| Слух / ZTN | В нужных арках и проходе +50/YA у PG идти тихо, слушать и сохранять варианты отхода | Требуются подтверждённый audible-event sensor, геометрия/координаты и сценарная проверка; не заменять WH |
| Оружие | Дистанция, шум, собственный ammo/self-splash и допустимая оценка остатка HP; не упускать добивание | Есть свежий hit-based выбор/lease. Слух вне LOS и полный контроль исполнения не закрыты |
| Low stack | Лечение, короткий безопасный размен и выход вместо бесконечного безресурсного push | Веса восстановления есть; полный маршрут отхода требует доказательств |
| Преследование | Давить после подтверждённого урона, не преследовать за стеной по скрытой позиции | Полноценный chase controller/потеря контакта отдельно от finishing policy |
| RG / ракета | Использовать подтверждённый вражеский rail shot/reload window; dodge видимой ракеты и осмысленный ответ на подброс | Нужны event/projectile/clearance sensors. Ground RG gate не равен полному dodge-контроллеру |
| Концовка | При отставании в последнюю минуту переходить к активному перехвату; тильт, GGWP и настоящий FF различать | Это требование поведения не подменяется текущим отдельным FF-окном4–6 минут |
| Respawn | Задержка/направление ввода должны уважать движок и lifecycle | `+forward`/`+V` не объявлены гарантией другого spawn; неопределённое значение `+V` не превращать в контракт |
| Первый / второй цикл | RA либо MH+YA, затем нужные основные пушки; заранее готовиться к RA/выгодной верхней позиции следующего цикла | Нужны проверенные точки/время/исключения delay и раннего фрага. «80% случаев» из описания владельца не считать автоматически sensor probability или достигнутой метрикой |
| Уровни силы | Сначала сильный профиль и проверяемые навыки, затем диапазоны Elo/точности | Конкретные неподтверждённые Elo/accuracy не заполнять выдуманными числами |

Декабрьские уточнения по слушанию, циклам и плавности находятся также в
[локальном follow-up владельца](../../SERVER_WORK_20261210/bot-version-v208/BOT_AGENT_FOLLOWUP_2026-12-10_RU.md).
Этот snapshot **не в Git**. Само количество требований/демок не доказывает
исполнение навыка.

## Старые, неактивные и конфликтующие числа

| Значение / формулировка | Как трактовать сейчас | Источник |
|---|---|---|
| Старый FF35%, отставание15 и простой kick | Удалён из декабрьского chat; текущая цепочка — отдельная62.5% policy с native result | [current chat marker](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L234) |
| FF около30% ±10–15п.п., 3–4 минуты, 8:0/10:0,1–3 majors | Предыдущий ввод26.11; не текущая декабрьская формула | [старый локальный resume](../../PsyZ0r-bot/v2/docs/V2_RESUME_20261126_RU.md#L9) |
| FF65%, поправка около±5п.п., дефицит8–10 и последняя1–2 минуты | Ранее обсуждавшийся ориентир; не текущие eligibility/числа | [старый V2-F11](V2_0_0_RED_RJ_INSTRUCTION_RU.md#L75) |
| `surrender_probability=0.1` | Локальная поведенческая модель, не серверный native FF62.5% | [core.ini](../config/core.ini#L22). [behavior.json](../config/behavior.json#L2) сам помечен documentation mirror |
| Пять профилей / реакции500,350,240,170,120мс / интервалы300,220,150,100,75мс | Все `execution_enabled=false`; accuracy/aim_error=null. Это не работающий live Elo и не обещанный процент accuracy | [difficulty.json](../config/difficulty.json#L9) |
| Локальное предложение уровня | Initial level3; минимум120с и10 боевых samples; clear margin5 и ratio0.25; reply timeout90с | **Локальный протокол**, не численная калибровка движка: [difficulty.json](../config/difficulty.json#L2) |
| Старая accuracy таблица | MG39[37..43], SG30[23..40], GL6[2..9], RL34[28..40], LG36[32..40], RG49[40..58], PG12[10..15] | [accuracy_runtime.cfg](../config/accuracy_runtime.cfg). При свежем PreAlpha=0 она не является активным cap или гарантированным результатом |
| Strafe beat каждые300мс | Старый механизм удалён; сейчас фиксированная сторона на burst1800мс | [movement report](MOVEMENT_FIX_20261210_RU.md#L13) |
| «Весь RJ не дольше6.5с» | Неверное упрощение: `jump_since` сбрасывается между фазами; отдельные пределы указаны выше | [Psyz_V2JumpMove](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_v2.h#L297) |
| «Чат не чаще раза в12с» / «ответ через4с» |12с относится к обычному `say`; forced topics имеют отдельный путь. Реальный диалоговый cooldown8с; комментарий4с устарел | [say](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L236), [dialogue](../../SERVER_WORK_20261210/bot-ff-damage/candidate/psyz_chat.py#L296) |
| Owner50/100/150 gauntlet damage | Не выдавать за полностью реализованный native revenge: native и chat имеют указанные выше разные условия | [owner requirements](OWNER_REQUIREMENTS_20261019_RU.md), [native hit](https://github.com/malosmysla-lang/Project_Psyz0r_bot/blob/535d429d155bf48dadfa7c1a505ace6dd2e75580/adapter/native/psyz_finish087.h#L17) |
| 100/150 / подход за2–3с / все RA/plasma routes /80% spawn target | Требования и ориентиры, не автоматически пройденные навыки или гарантированные sensor values | [V2 вводная](V2_0_0_RED_RJ_INSTRUCTION_RU.md), [consolidation](PROJECT_CONSOLIDATION_20261201_RU.md) |
| 153/284 ID, количество демок, unit tests, `deployed_verified` | Документальная сверка/объём данных/технические проверки, не приёмка всех функций | [consolidation](PROJECT_CONSOLIDATION_20261201_RU.md), [owner test](F01C_OWNER_TEST_20261201_RU.md) |
| `sv_idleExit=120` | Не боевая политика; операционный параметр, вызывавший завершение пустой комнаты. На свежей проверке установлен0 | Локальная [ROOM_PREPARATION.json](../out/week-review-20261212/ROOM_PREPARATION.json), не в Git |

## Правила использования этого справочника

- Не смешивать требование владельца, код, включённый флаг, доступный сенсор и
  наблюдавшийся результат игры в один статус «готово».
- При изменении кода или runtime фиксировать новую дату, exact source/build SHA,
  условия проверки и ограничения. Квитанция10.12 не заменяет проверку12.12;
  fresh readiness12.12 не заменяет новую дуэль.
- Не переносить внешние snapshots, upstream sources, assets, демки, binaries,
  приватные конфиги и секреты в Git ради удобства ссылок. Локальные внешние
  ссылки этого документа явно не являются опубликованными файлами.
- Не заполнять неподтверждённые Elo/accuracy/raw-input/sensor значения числами
  «для полноты». Оставлять их открытыми и указывать необходимое измерение.
- Игровая приёмка каждого изменения остаётся связкой: **файл/функция → код →
  таймкод демки → результат**, с повторной проверкой изменённых эпизодов.
