# Personal Assistant — CONTRIBUTING

Версія v1.0

Вимоги ТЗ і TECH мають пріоритет. Версія CONTRIBUTING.md у main є єдиним джерелом актуальних технічних домовленостей.

## 1\. Контекст і scope (вимоги)

CLI Personal Assistant: контакти (ім'я, адреса, телефон, email, день народження; створення, пошук за різними критеріями, редагування, видалення; перевірка телефону/email при створенні й редагуванні; список днів народження через задану кількість днів); текстові нотатки (створення, пошук, редагування, видалення); усі дані на диску в папці користувача, відновлення після перезапуску. Додатково: теги, пошук і сортування за тегами; пропозиція найближчої команди за введеним текстом. Ціль — повна реалізація основних та додаткових вимог проєкту.

TECH: CLI у циклі до виходу; меню на старті, далі за `help`; читабельність, помилки вводу не завершують програму; ООП, спадкування, композиція, валідація кожного поля, PEP 8, коментарі й документація, README, mentor review. Джерела: ТЗ XLSX A8–A18, A24–A27; TECH п. 1–14 та додаткові п. 1–2; План роботи, с. 1–4.

## 2\. Робочі технічні рішення v1.0

| Питання | Рішення | Статус |
| :---- | :---- | :---- |
| Python | 3.12 — мінімальна підтримувана версія; 3.12+ за умови сумісності; SET-02 фіксує фактичну версію для спільної перевірки | Робоче рішення |
| Storage | JSON, UTF-8, `Path.home() / '.personal_assistant' / 'data.json'` | Робоче рішення |
| CLI | `input()` і стандартна бібліотека для базового CLI; Rich лише як P2 у CLI-05 після P0/P1 | Робоче рішення |
| Suggestions | `difflib.get_close_matches` (stdlib) | Робоче рішення |
| Autocomplete | `prompt_toolkit` не входить до базових залежностей; лише P2 у CLI-05 після P0/P1 | Optional |
| Dev tools | `ruff`, `pytest`; SET-02 встановлює сумісні версії, перевіряє запуск і фіксує їх точними `==` у `requirements-dev.txt`; конфігурація Ruff у розділі 5 | Робоче рішення |
| Мова CLI, README | English; командна документація українською | Робоче рішення |
| Birthday rule | `birthdays N`: exact день N (default), upcoming 0..N включно; 29.02 → 28.02 у невисокосний рік (внутрішнє продуктове правило, не окрема вимога ТЗ) | Робоче рішення |
| Phone | 10 ASCII-цифр, без пробілів та плюса | Робоче рішення |
| Contact key | унікальне ім'я без урахування регістру; обов'язкове ім'я, інші поля optional | Робоче рішення |
| Note key | UUID, непорожній text; tags — список | Робоче рішення |
| Tag order | trim/casefold; вибрані теги першими, за кількістю збігів спадно; решта після них, ties — порядок книги | Робоче рішення |

Базова версія не має сторонніх runtime dependencies; `requirements.txt` може містити лише коментар. Rich / prompt\_toolkit — опційний P2 після перевірки P0/P1, не блокують реліз; якщо додаються, оновити requirements і README за звичайним процесом змін. Не потрібні БД, веб\-інтерфейс, зовнішній LLM API.

## 3\. Структура та ownership

```
project-XXXXXXXX/
  main.py                         # TL: composition, startup
  assistant/
    __init__.py
    contacts.py                   # DEV A: models, business logic
    contact_commands.py           # DEV A: contact handlers
    notes.py                      # DEV B: models, business logic
    note_commands.py              # DEV B: note handlers
    storage.py                    # TL ST-01; DEV B ST-02 після merge; TL review
    suggestions.py                # DEV A: difflib suggestions
    cli.py                        # SM: loop, registry, help, connect suggestions
    ui.py                         # SM: shared prompts and formatting
  tests/
    test_skeleton.py              # SET-02: shared contract tests
    test_contacts.py              # DEV A
    test_notes.py                 # DEV B
    test_storage.py               # TL ST-01; DEV B ST-02
    test_suggestions.py           # DEV A
    test_cli.py                   # SM
  README.md                       # DEV B, inputs from everyone
  CONTRIBUTING.md                 # TL
  requirements.txt                # TL: runtime deps
  requirements-dev.txt            # TL: dev deps
  pyproject.toml                  # TL: Ruff config
  .gitignore
```

Не змінювати чужі файли без короткого узгодження. TL контролює shared files; handlers належать авторам модулів, а не SM. Відсутній модуль не блокує старт іншого: виконавець SET-02 створює skeleton / stubs за робочими сигнатурами; не залишати stubs у фінальному коді.

## 4\. Робочі контракти (SET-02 синхронізує з skeleton)

### Models (без input/print/storage)

- `Field(value)`; `Name`, `Address`, `Phone`, `Email`, `Birthday` наслідують `Field`. `Contact` використовує поля через композицію; `AddressBook` містить контакти.  
- `Contact`: `name: str`, `address: str | None`, `phone: str | None`, `email: str | None`, `birthday: date | None` як зовнішні значення; внутрішньо можуть бути Field objects. `to_dict() -> dict`, `from_dict(data) -> Contact`.  
- `AddressBook.add_contact(name, *, address=None, phone=None, email=None, birthday=None) -> Contact`; `get_contact(name) -> Contact`; `list_contacts() -> list[Contact]`; `update_contact(name, /, **changes) -> Contact`; `delete_contact(name) -> None`; `search_contacts(query, *, field="name") -> list[Contact]`; `upcoming_birthdays(days, *, today=None, exact=False) -> list[tuple[Contact, date]]`; `to_dict() -> list[dict]`, `from_dict(data) -> AddressBook`.  
- **Уточнення v1.0:** у `update_contact` старе ім’я передається лише позиційно, нове — як `name` у `changes` (наприклад, `book.update_contact("Anna", name="Hanna")`). Зберігаються правила унікальності й атомарності валідації. Виклики зі старим ім’ям як keyword argument необхідно адаптувати. Тип результату не змінюється.  
- `Note`: `id: str`, `text: str`, `tags: list[str]`; `to_dict() -> dict`, `from_dict(data) -> Note`. `NoteBook` містить нотатки.  
- `NoteBook.add_note(text) -> Note`; `get_note(note_id) -> Note`; `list_notes() -> list[Note]`; `update_note(note_id, text) -> Note`; `delete_note(note_id) -> None`; `search_notes(query) -> list[Note]`; `add_tags(note_id, tags) -> Note`; `find_by_tag(tag) -> list[Note]`; `sort_by_tags(tags) -> list[Note]`; `to_dict() -> list[dict]`, `from_dict(data) -> NoteBook`.  
- Для помилок вводу/дублікатів/невідомого ключа — `ValueError` з коротким повідомленням. Не змінювати запис, поки всі нові значення не валідовані. Не ловити `Exception` всередині моделей. Дата вводу `DD.MM.YYYY`, на диску ISO `YYYY-MM-DD`. Підтримати пробіли у тексті.

### Storage (TL: ST-01; DEV B: ST-02 після merge)

- `load_data(path: Path) -> dict`; `save_data(data: dict, path: Path) -> None`.  
- `main.py` створює `AddressBook.from_dict(data['contacts'])`, `NoteBook.from_dict(data['notes'])`; callback `on_change() -> None` серіалізує обидві колекції та викликає `save_data`.  
- JSON: `{"schema_version": 1, "contacts": [], "notes": []}`. Контакт — поля вище, note — `id`, `text`, `tags`. Missing file → порожні колекції; corrupt/schema mismatch → явна помилка, не перезаписувати файл; запис через temporary file \+ replace. Save після успішної мутації, повідомлення про success лише після успішного save. За помилки збереження повідомити, що зміни в пам'яті ще не збережено, дозволити retry, не виходити мовчки з незбереженими змінами. Тести з тимчасовим шляхом, не з реальними даними.

### Уточнення v1.0: callback, помилки збереження та dirty state

- `main.py` є єдиним власником dirty state. `on_change() -> None`: перед спробою збереження позначає стан як незбережений; після успішного запису обох колекцій скидає dirty state та повертає `None`. При невдалому записі залишає dirty state, не відкочує вже валідну мутацію в пам'яті.  
- `assistant/storage.py` визначає спільний виняток `SaveError(OSError)` (без додаткових полів). `on_change` перетворює очікувані помилки запису (`OSError`, у тому числі помилки replace) на `SaveError` із зрозумілим повідомленням і збереженням причини (`raise ... from ...`). Очікувані помилки серіалізації при записі також повідомляються як помилки збереження, а не як помилки вводу; не перехоплювати всі `Exception` без розбору. Помилки load/schema/record при старті обробляються окремо, без запуску з порожніми книгами та без перезапису пошкоджених даних.  
- Handlers A/B: валідна мутація → `on_change()` → `ui.success(...)` тільки якщо збереження успішне. `SaveError` не перехоплюється handlers і доходить до CLI. Помилки вводу, дублікати та невідомі ключі — `ValueError` за контрактом моделей. Повернення `False` з `on_change` не використовується.  
- `main.py` передає CLI callback `has_unsaved_changes() -> bool` для читання dirty state. CLI перехоплює `SaveError` окремо від `ValueError`, повідомляє, що зміни в пам'яті не записано, пропонує `retry-save`, повертається до prompt. Не повідомляти success і не пропонувати повторно виконувати мутацію замість retry.  
- `retry-save`: якщо dirty state є, викликає той самий `on_change()` без повторної мутації; успіх очищує dirty state. Якщо змін немає — нейтральне повідомлення. Подальша успішна мутація зберігає поточний стан обох книг. При `exit`/`close`/`Ctrl+C`/EOF із dirty state — явне попередження й підтвердження виходу, якщо ввід доступний; без доступного вводу не приховувати ризик втрати незбережених змін.  
- SET-02: stub `SaveError`, сигнатури callback та dirty state; TL: реалізація у main (ST-01/інтеграція); DEV B: захист storage.py після ST-01 (ST-02); SM: CLI catch, retry та exit; DEV A/B: handlers за спільним контрактом. Перевірити успішний запис, невдалий запис без success, незмінність попереднього файлу, retry без повторної мутації, збереження обох книг і поведінку при виході.

### CLI (SM \+ DEV A/B)

- `cli.run(book, notes, on_change, *, has_unsaved_changes) -> None` (SM; keyword-only callback `has_unsaved_changes: Callable[[], bool]`). `contact_commands.get_handlers(book, on_change) -> dict[str, Callable[[], None]]` (A); `note_commands.get_handlers(notes, on_change) -> dict[str, Callable[[], None]]` (B).  
- Registry SM об'єднує handlers, `help`, `exit` (alias `close`), `retry-save` за потреби. Команда вводиться окремо, handler запитує поля через `ui.prompt(label) -> str`. `ui.success(message)`, `ui.error(message)`, `ui.info(message)`, `ui.show_contacts(contacts)`, `ui.show_notes(notes)`, `ui.show_birthdays(items, *, today=None)` — shared functions (SM). Усі handlers використовують їх, не створюють власний стиль. `ui.info(message) -> None` — нейтральні повідомлення: порожня книга, немає збігів, скасування видалення, відсутність змін; `success` — успішна дія, `error` — помилка. Нейтральні повідомлення не змінюють дані.  
- **Уточнення v1.0 для birthdays:** `upcoming_birthdays` зберігає формат `list[tuple[Contact, date]]`. Handler один раз визначає `today = date.today()` та передає його до `upcoming_birthdays(..., today=today, exact=...)` і `ui.show_birthdays(items, today=today)`. UI обчислює `days left = (celebration_date - today).days`; якщо `today` не передано, використовує `date.today()`. Це забезпечує узгоджені дати й відтворювані тести. Існуючі виклики `show_birthdays(items)` залишаються допустимими.  
- Contact commands: `add-contact`, `list-contacts`, `edit-contact`, `delete-contact`, `find-contact`, `birthdays`. Note commands: `add-note`, `list-notes`, `edit-note`, `delete-note`, `find-note`, `add-tag`, `find-tag`, `sort-notes`. `suggestions.suggest_command(text, commands) -> str | None` (DEV A) — get\_close\_matches(n=1, cutoff=0.6), SM показує результат із registry, без автовиконання. Ніякої автоматичної зміни даних за fuzzy suggestion.  
- `edit-contact`: порожній ввід \= залишити старе; `-` очищає optional поле; ім’я змінюється лише на унікальне непорожнє. `delete-*` — підтвердження. Порожній/невідомий ввід, відсутні записи, неправильні типи — зрозуміле повідомлення, цикл триває. `Ctrl+C`/EOF — безпечне завершення з урахуванням незбережених змін.

## 4a. Продуктові правила

- Контакти: ім’я обов’язкове; інші поля optional. Trim для імені й адреси; порожнє optional → None. Ім’я унікальне casefold, пробіли всередині дозволені. Phone рівно 10 ASCII-цифр, str, без пробілів/плюса (локальний навчальний формат, не міжнародний стандарт). Email — базова синтаксична перевірка: один @, непорожні local/domain, крапка в домені, непорожні частини домену, без пробілів; не перевіряємо реальне існування. Birthday DD.MM.YYYY, реальна дата не в майбутньому, ISO на диску. Add/edit/load застосовують ті самі правила; invalid update не мутує дані.  
- `find-contact`: критерій name або phone; name substring casefold, phone substring ASCII-цифр; порожній query відхиляється. Вивід 0/1/N у порядку книги. Birthday search окремою командою.  
- `birthdays`: N — невід’ємне ціле, режим exact (default CLI) або upcoming; передати `exact=True` для exact. Exact: день народження у цільовому році припадає саме на today+N (навіть якщо N \> 365); upcoming: найближчий день народження у \[today, today+N\], кожен контакт один раз. N=0 сьогодні; 29.02 → 28.02 у невисокосний рік (робоче правило проєкту; дата народження на диску не змінюється); без дати пропустити, overflow → ValueError. Сортувати дата, потім ім’я; показати days left.  
- Нотатки — незалежна книга, не прив’язані до контактів, UUID, непорожній text після trim. Редагування зберігає id/tags. `find-note` — substring casefold лише text. Tags: comma-separated, trim/casefold, без порожніх елементів, без дублікатів. `find-tag` — exact нормалізований тег; `sort-notes` — один/кілька тегів, спочатку будь-які збіги за кількістю спадно, потім усі інші (включно без тегів); ties — порядок книги. Сортування не змінює дані. Порожній вибір → ValueError. Приклад work, urgent: \[work+urgent\], \[work\], \[urgent\], \[home\], \[\].  
- JSON обрано як простий читабельний формат для вкладених контактів/тегів; CSV незручний для списків; pickle прив’язаний до Python-об’єктів та небезпечний для неперевірених файлів. ТЗ не обмежує формат. ST-02: DEV B редагує storage.py/test\_storage.py після ST-01; TL інтегрує main та dirty state, SM підключає retry-save. Помилковий JSON/schema/record не завантажувати як пусті дані. Save failure не знищує попередній файл; не повідомляти success до save. На exit/EOF/Ctrl+C попередити про незбережені зміни; підтвердити вихід, якщо ввід доступний.  
- Кожен handler викликає on\_change лише після успішної мутації; read-only команди не зберігають. Спільні UI helpers відповідають за presentation, моделі не викликають input/print. Детальні Acceptance Criteria — у відповідних картках Trello.

## 5\. Coding conventions та Definition of Done

**Ціль якості:** максимально повна та коректна реалізація вимог із ТЗ і TECH-критеріїв, обґрунтовані рішення та розуміння коду авторами. Загальні критерії «Критерії оцінювання MS in CS» (с. 1–2, рівні A/A+) використовуємо як додатковий орієнтир якості, а не нові функціональні вимоги або гарантію бала. Застосовність шкали до командного проєкту уточнюємо у ментора; правила повторної здачі домашніх завдань автоматично не переносимо.

- PEP 8; 4 spaces, snake\_case для функцій/змінних, PascalCase для класів, UPPER\_CASE для констант; англійські імена. line-length 79 (PEP 8), type hints для public functions, короткі docstrings для класів і неочевидної логіки. Уникати зайвих абстракцій та коментарів до очевидних рядків.  
- **Конфігурація Ruff v1.0:** виконавець SET-02 фіксує однакові перевірені версії `pytest` і `ruff` у `requirements-dev.txt`; `pyproject.toml` у корені репозиторію визначає спільну конфігурацію:

  ```toml

  [tool.ruff]

  line-length = 79

  target-version = "py312"


  [tool.ruff.lint]

  select = ["E", "F", "W", "I"]

  ```

  `target-version = "py312"` відповідає мінімальній підтримуваній версії Python 3.12. `TRY004` не входить до обраного набору; для очікуваних помилок вводу/валідації у моделях зберігаємо узгоджений `ValueError`, не змінюємо його лише через lint. Не маскувати програмні помилки чи неочікуваний `TypeError`. Якщо Ruff повідомляє E501 після форматування, виправляємо довгі рядки вручну; винятки з правил лише після спільного погодження. Використовувати погоджену версію Ruff з `.venv`, а не різні глобальні інсталяції.

- Перед PR: запустити власний модуль / тест, перевірити happy path та invalid input. Обов’язкові команди після встановлення dev deps: `python -m pytest`, `python -m ruff check .`, `python -m ruff format --check .`; перед commit форматувати лише власні змінені файли, наприклад `python -m ruff format assistant/contacts.py tests/test_contacts.py` (підставити свої файли). Не запускати `ruff format .` для всього проєкту без погодження TL. Зміни конфігурації або інструментів фіксуються у спільних файлах.

- Не commit реальні контакти, data files, секрети, `.venv`, кеші. Використовувати синтетичні дані. `main` має запускатися; optional polish не блокує P0/P1.

- Перевіряти не лише власний модуль, а й сумісність із залежними модулями: imports, сигнатури, формат даних, спільні UI helpers, збереження даних. Перед PR після синхронізації з `main` повторити повний доступний набір тестів, Ruff та ручну перевірку пов’язаного сценарію. Тести мають використовувати синтетичні дані й тимчасові файли.

- Для суттєвих технічних рішень коротко пояснити причину вибору, релевантні альтернативи та компроміси (у PR або поясненні автора). Вибирати доречні засоби Python, не ускладнювати рішення заради оригінальності. Автор має вміти пояснити власний внесок, логіку, обробку помилок, обмеження та перевірки.

- Task Done: acceptance criteria пройдено, код зрозумілий автору, tests/README актуальні, PR reviewed і merged; інтегрований код у `main` перевірено після merge. Для кожного учасника — власний змістовний прийнятий PR, посилання у Trello та LMS.

## 5a. Зміни вимог та review

Зміни технічних контрактів проводяться за визначеним нижче порядком. Незалежний review PR та перевірки залишаються обов’язковими.

Перед coding прочитати повну картку й залежні файли. Якщо запропонований AC чи контракт потребує зміни, описати в картці/Slack: поточне правило, нове правило, причина та залежні модулі. TL погоджує технічний вплив, SM фіксує AC/scope у backlog, автори залежних модулів підтверджують; TL оновлює цей файл у main. До цього не змінювати signature/schema/поведінку одноосібно. PR містить перевірку кожного AC (test або ручні steps/expected/actual), reviewer перевіряє їх; спільний Definition of Done також обов’язковий.

### Code Review

- Автор спочатку сам перевіряє код за AC, запускає тести та переглядає `git diff` (зокрема зміни поза своєю зоною відповідальності).  
- TL (або інший учасник для PR самого TL) проводить review на основі актуального коду `main`, змін у PR, CONTRIBUTING.md, картки Trello та результатів перевірок.  
- Reviewer перевіряє функціональні вимоги, сумісність, валідацію, exceptions, ризик втрати даних, регресії, ООП/PEP 8, достатність тестів та необґрунтовані зміни чужих файлів. Для кожного зауваження зазначити файл/рядок (якщо доступний), проблему, вплив та мінімальне виправлення.  
- Reviewer також оцінює доречність Python-концепцій, простоту й обґрунтованість суттєвих рішень, читабельність та актуальність документації. Не вимагати нових функцій або складніших підходів лише заради вищого бала.  
- Reviewer відповідає за обґрунтованість результатів перевірки. За нерозв’язаних технічних питань звернутися до ментора.  
- Critical (помилки, несумісність, втрата даних або порушення обов’язкових AC) і Major, що блокують коректну роботу, виправити до merge. Minor/polish не має затримувати реліз. Не вимагати рефакторингу без необхідності. Після виправлення повторити перевірки.  
- Опційно TL може налаштувати GitHub Actions (`.github/workflows/ci.yml`) для встановлення погоджених залежностей, Ruff та pytest на PR і `main`, а також захист `main` з обов’язковими перевірками, якщо це не затримує розробку. Якщо CI відсутній, ті самі перевірки виконуються локально; відсутність CI не скасовує тестування.

## 6\. Git workflow

1. `git clone <repo-url>` один раз. GitHub `main` — єдине джерело інтегрованого коду. Перед новою задачею перевірити `git status`; зберегти власні незавершені зміни у своїй гілці (commit або погоджений stash). На чистому робочому дереві: `git switch main`, `git pull --ff-only origin main`. Якщо pull не вдався, не продовжувати до з’ясування причини.  
2. `git switch -c feature/<task-id>-short-name` (або `fix/...`). Редагувати лише погоджені файли. Не створювати нову гілку від застарілої локальної копії `main`.  
3. `git status`, `git diff`, `git add <files>`, `git commit -m "AB-01: implement contact validation"`. Перед PR (і повторно, якщо `main` змінився під час review) у власній гілці з чистим робочим деревом: `git fetch origin`, `git merge origin/main`. Якщо виникли conflicts — узгодити вирішення з власником файлу; не вибирати автоматично всі свої або всі чужі зміни. За потреби незавершений merge можна скасувати через `git merge --abort`.  
4. Після синхронізації повторити тести, Ruff та ручну перевірку. `git push -u origin <branch>` для першого push гілки, далі `git push`.  
5. Відкрити PR до `main`: ID задачі, зміни, як перевірено, залежності, вплив на інші модулі та потреба оновити спільні домовленості. TL review; PR самого TL перевіряє інший учасник. Якщо SM виконує SET-02 як backup, її PR також перевіряє інший учасник. Merge лише після review та успішних погоджених перевірок. Не push напряму у `main` після початкового setup, не force-push чужі гілки.  
6. Після merge TL/відповідальний за інтеграцію отримує актуальний `main`, запускає застосунок, повторює автоматизовані перевірки та ключовий інтеграційний сценарій. Автор перевіряє результат своєї задачі в інтегрованій версії. У разі регресії повідомити команду, створити fix/PR; не залишати `main` у неробочому стані. Оновити Trello після підтвердження результату. Інші учасники отримують зміни перед наступною задачею або синхронізують поточну гілку за кроком 3\.

&nbsp;