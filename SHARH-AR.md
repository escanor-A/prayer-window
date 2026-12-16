# شرح بالعامية المصرية

## المشكلة ببساطة

المحاضرة أو اللاب مش عارفين حاجة عن الأذان، بس إنت اللي قاعد جواهم. ومواعيد الصلاة بتتغير كل كام يوم، فسؤال زي "أنا هصلي العصر فين وأنا في محاضرة من 2 لـ 3:30؟" محتاج جواب محدد: كام دقيقة عندي، وأنهي محاضرات الأسبوع دي هتتصادم مع الصلاة.

التطبيقات بتقولك "العصر كام". البرنامج ده بيقولك النص التاني: أنهي جلسة عندك بتتقاطع مع الأذان، وكام دقيقة.

## من فين الأرقام

من [Aladhan API](https://aladhan.com/prayer-times-api)، بإصدار `timingsByCity`، والـ method رقم 5 وهو **Egyptian General Authority of Survey** يعني الطريقة اللي بتتحسب بيها المواعيد في مصر. الـ API مجاني ومش محتاج key. البرنامج بيطبع كمان اسم الطريقة والتاريخ اللي رجعوا من الـ API، علشان تشوف إنت أخدت إيه مش تثق من غير ما تشوف.

لو الـ API وقع، البرنامج بيوقف ويطلّع الخطأ. مفيش نسخة محفوظة بيرجع لها، لأن وقت محفوظ ممكن يكون غلط.

## الملف اللي بتديه

`example-timetable.csv` مثال مش جدول حد حقيقي. تنسخه وتغيّر السطور:

```csv
day,start,end,title
Wednesday,09:00,10:30,Advanced Networks lecture
```

- `day`: اسم اليوم بالإنجليزي، والمقارنة مش حساسة لحالة الحروف. `*` معناها كل يوم.
- `start` و`end`: 24 ساعة بصيغة `HH:MM`.
- لو سطر نهايته قبل بدايته، البرنامج بيرفضه بدل ما يعديه بصمت.

## `prayer_window.py` سطر بسطر

### الاستيراد والثوابت

```python
import argparse, csv, json, urllib.parse, urllib.request
from datetime import date, datetime, timedelta

API = "https://api.aladhan.com/v1/timingsByCity/{day}?city={city}&country=Egypt&method=5"
PRAYERS = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")
```

- `csv` من الـ standard library بتقرا الجدول من غير أي مكتبة خارجية.
- `urllib.parse.quote` بتشفّر اسم المدينة (مسافات، حروف عربية) علشان يبقى **URL** سليم.
- `API` فيه `{day}` و`{city}` كـ **placeholders**، وبنستخدم `.format()` بعدين.
- `PRAYERS` **tuple** فيها الصلوات الخمس اللي بنعرضها بالترتيب.

### قراءة الرد

```python
def fetch_json(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": "prayer-window"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)
```

- `headers` فيها `User-Agent` لأن بعض الـ APIs بترفض الطلبات من غير اسم.
- `timeout` بيمنع إن السكربت يعلّق لو الشبكة واقفة.
- `json.load(response)` بتحوّل الرد لـ **dict** على طول.

### جلب المواعيد

```python
def prayer_times(city, day):
    url = API.format(day=day.strftime("%d-%m-%Y"), city=urllib.parse.quote(city))
    data = fetch_json(url)
    timings = data["data"]["timings"]
    times = {name: to_time(timings[name]) for name in PRAYERS}
    return times, data["data"]["meta"]["method"]["name"], data["data"]["date"]["readable"]
```

- `day.strftime("%d-%m-%Y")` هو الشكل اللي الـ API بيطلبه (يوم-شهر-سنة)، مش ISO.
- الـ **dict comprehension** بتلف على الصلوات الخمس وتحوّل كل واحدة لـ `time` object.
- الدالة بترجع **tuple** فيه المواعيد + اسم الطريقة + التاريخ، علشان الطباعة تقول الحقيقة كاملة.

### تحويل النص لوقت

```python
def to_time(text):
    return datetime.strptime(text.strip().split()[0], "%H:%M").time()
```

- `strip().split()[0]` بتاخد أول جزء من النص، لأن بعض الردود بترجّع `"14:42 (EET)"`. من غير كده الـ parsing هيفشل.
- `.time()` بترمي التاريخ وتخلي الوقت بس.

### قراءة الجدول

```python
def read_timetable(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        missing = {"day", "start", "end", "title"} - set(row)
        if missing:
            raise ValueError("timetable row is missing columns: {}".format(", ".join(sorted(missing))))
    return rows
```

- `csv.DictReader` بيقرا أول سطر كأسماء أعمدة، وكل سطر بعده بيبقى **dict**.
- `newline=""` شرط مذكور في وثائق Python علشان الـ CSV يقرا صح على كل الأنظمة.
- فحص الأعمدة: `set(row)` هي أسماء الأعمدة اللي لقاها، والطرح بيطلع الناقص. رسالة واضحة أحسن من `KeyError` بعدين.

### الجلسات اللي في اليوم ده

```python
def sessions_for(rows, day):
    weekday = day.strftime("%A").lower()
    return [row for row in rows if row["day"].strip().lower() in (weekday, "*")]
```

- `%A` بيرجّع اسم اليوم بالإنجليزي (`Wednesday`)، و`lower()` بتخلي المقارنة مش حساسة للحروف.
- `in (weekday, "*")` بتدعم سطر معناه "كل يوم".

### قلب البرنامج: التقاطع

```python
def overlap_minutes(start, end, window_start, window_end):
    first = max(start, window_start)
    last = min(end, window_end)
    return max(0, int((last - first).total_seconds() // 60))
```

- الفكرة كلها في سطرين: بداية التقاطع هي **الأكبر** من البدايتين، ونهايته هي **الأصغر** من النهايتين.
- لو النتيجة سالبة (مفيش تقاطع) `max(0, ...)` بترجّع صفر بدل رقم سالب.
- `// 60` قسمة صحيحة بتحول الثواني لدقائق كاملة، و`int` للتأكيد.

### تجميع النتايج

```python
def collisions(sessions, times, day, window_minutes):
    for row in sessions:
        start = datetime.combine(day, to_time(row["start"]))
        end = datetime.combine(day, to_time(row["end"]))
        if end <= start:
            raise ValueError(...)
        for name, at in times.items():
            window_start = datetime.combine(day, at)
            window_end = window_start + timedelta(minutes=window_minutes)
            shared = overlap_minutes(start, end, window_start, window_end)
```

- `datetime.combine(day, time)` بتحوّل (تاريخ + وقت) لـ `datetime` واحد، وده اللي بيسمح بالطرح بينهم.
- كل صلاة بتتحول لـ **window**: تبدأ من وقت الأذان وتنتهي بعد `window_minutes`.
- `timedelta(minutes=...)` هي الطريقة الصح لجمع دقايق على وقت، مش جمع أرقام.

### العرض

```python
    width = max(len(item["title"]) for item in result["collisions"]) + 2
    print("  {:<{w}}{:<12}{} at {}  window {}  overlap {} min".format(..., w=width))
```

- العرض بعرض محسوب من أطول عنوان، علشان الجدول يفضل مستقيم مهما كانت أسماء المواد.
- `{:<{w}}` ده **nested format spec**: العرض نفسه متغير.

## الـ tests

`test_prayer_window.py` بيختبر الحساب من غير إنترنت:

- `overlap_minutes` في أربع حالات: مفيش تقاطع، الـ window جوه الجلسة، تقاطع جزئي، وجلسة بتنتهي **بالظبط** عند الأذان (لازم تكون صفر).
- جلسة نهايتها قبل بدايتها لازم ترمي `ValueError`.
- مطابقة اليوم، وإن `*` بتشتغل كل يوم.

## الفقرة اللي تقولها بصوت عالي

> المحاضرات مش بتعرف حاجة عن الأذان، بس الطالب اللي قاعد جواها عارف. البرنامج ده بيجيب مواعيد الصلاة لمدينة في مصر من Aladhan API بالطريقة المصرية الرسمية، ويقرا جدولك الدراسي من ملف CSV، ويقولك أنهي محاضرة بتتقاطع مع أنهي صلاة وكام دقيقة بالظبط. الحسبة نفسها بسيطة: كل صلاة بتبقى window من وقت الأذان لمدة نص ساعة، والتقاطع بينه وبين المحاضرة هو أكبر بداية وأصغر نهاية. وفيه اختبارات بتشتغل من غير إنترنت، والبرنامج بيطبع اسم طريقة الحساب والتاريخ اللي جابه من الـ API علشان تشوف إنت واخد إيه.
