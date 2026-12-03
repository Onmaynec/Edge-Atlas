import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, OPERATIONS, canonical, validate_cases
from edgeatlas.reference import typed

VERSION = "0.1.0"
cases = []
counters = collections.Counter()
descriptions = {
    "unicode.nfc": ("Проверяет каноническую композицию Unicode NFC.", "Checks Unicode NFC canonical composition."),
    "unicode.nfd": ("Проверяет каноническую декомпозицию Unicode NFD.", "Checks Unicode NFD canonical decomposition."),
    "unicode.nfkc": ("Проверяет совместимую композицию Unicode NFKC.", "Checks Unicode NFKC compatibility composition."),
    "unicode.nfkd": ("Проверяет совместимую декомпозицию Unicode NFKD.", "Checks Unicode NFKD compatibility decomposition."),
    "number.int64_fits": ("Проверяет принадлежность диапазону знакового 64-битного целого.", "Checks membership in the signed 64-bit integer range."),
    "number.uint64_fits": ("Проверяет принадлежность диапазону беззнакового 64-битного целого.", "Checks membership in the unsigned 64-bit integer range."),
    "number.safe_integer": ("Проверяет безопасный целочисленный диапазон binary64, а не все точно представимые числа.", "Checks the safe binary64 integer range, not all exactly representable integers."),
    "number.decimal_add": ("Складывает две десятичные строки без округления.", "Adds two decimal strings without rounding."),
    "date.gregorian": ("Проверяет действительность даты в пролептическом григорианском календаре, годы 0001–9999.", "Validates a proleptic Gregorian date in years 0001–9999."),
    "date.rfc3339_subset": ("Проверяет строгий профиль RFC 3339: T/Z в верхнем регистре, без високосных секунд.", "Checks the strict RFC 3339 profile: uppercase T/Z, no leap seconds."),
    "json.valid": ("Проверяет синтаксис JSON по RFC 8259, без расширений NaN/Infinity.", "Checks RFC 8259 JSON syntax, without NaN/Infinity extensions."),
    "json.unique_keys": ("Проверяет профиль JSON с уникальными именами членов каждого объекта.", "Checks the JSON profile requiring unique member names in each object."),
    "json.decode_string": ("Проверяет декодирование JSON-строки и её экранирования.", "Checks decoding of a JSON string and its escapes."),
    "csv.rows": ("Проверяет ожидаемые поля и строки в ограниченном CSV-профиле RFC 4180.", "Checks expected fields and records in a restricted RFC 4180-style CSV profile.")
}


def add(operation, subcategory, tag, ru, en, kind, value, result_kind, expected):
    info = OPERATIONS[operation]
    category = info["category"]
    counters[category] += 1
    description_ru, description_en = descriptions[operation]
    cases.append({
        "id": f"EA-{category}-{counters[category]:06d}", "revision": 1, "schema_version": VERSION,
        "category": category, "subcategory": subcategory, "tags": [tag],
        "title": {"ru": ru, "en": en},
        "description": {"ru": description_ru, "en": description_en},
        "input": typed(kind, value), "operation": operation,
        "expectations": [{"scope": info["scope"], "profile": info["profile"], "assertion": "equals",
                          "value": typed(result_kind, expected), "reference": info["reference"]}],
        "provenance": {"kind": "original", "method": "authored-fixture", "reference": info["reference"]},
        "license": "CC0-1.0", "verification": {"status": "verified", "method": "explicit-expected-reference-check", "runtime": "CPython 3.12 / Unicode 15.0.0"},
        "status": "active", "risk": "ordinary", "introduced_in": VERSION
    })


def unicode_cases():
    sets = {
        "nfc": [
            ("Латинская острая", "Latin acute", "e\u0301", "é"),
            ("Латинская тяжёлая", "Latin grave", "a\u0300", "à"),
            ("Кольцо над A", "Ring over A", "A\u030a", "Å"),
            ("Тильда над n", "Tilde over n", "n\u0303", "ñ"),
            ("Седиль", "Cedilla", "c\u0327", "ç"),
            ("Кириллическая ё", "Cyrillic yo", "е\u0308", "ё"),
            ("Кириллическая й", "Cyrillic short i", "и\u0306", "й"),
            ("Греческая альфа с ударением", "Greek alpha tonos", "α\u0301", "ά"),
            ("Греческая йота с диэрезисом", "Greek iota diaeresis", "ι\u0308", "ϊ"),
            ("Вьетнамский двойной знак", "Vietnamese stacked marks", "a\u0306\u0301", "ắ"),
            ("Хангыль LV", "Hangul LV", "\u1100\u1161", "가"),
            ("Хангыль LVT", "Hangul LVT", "\u1100\u1161\u11a8", "각"),
            ("Хангыль LV плюс T", "Hangul LV plus T", "가\u11ab", "간"),
            ("Ангстрем", "Angstrom sign", "Å", "Å"),
            ("Знак Кельвина", "Kelvin sign", "K", "K"),
            ("Знак Ома", "Ohm sign", "Ω", "Ω"),
            ("Порядок диакритик", "Canonical mark ordering", "q\u0301\u0323", "q\u0323\u0301"),
            ("Японская озвончённая кана", "Japanese voiced kana", "か\u3099", "が"),
            ("Полузвонкая кана", "Japanese semi-voiced kana", "は\u309a", "ぱ"),
            ("Лигатура не меняется в NFC", "Ligature remains in NFC", "ﬁ", "ﬁ"),
            ("Эмодзи с ZWJ", "Emoji ZWJ sequence", "👩‍💻", "👩‍💻"),
            ("Селектор варианта", "Variation selector", "✈️", "✈️"),
            ("Метка без основы", "Standalone combining mark", "\u0301", "\u0301"),
            ("Пустая строка", "Empty text", "", ""),
            ("Составной символ с точкой", "Composed dot below", "d\u0323", "ḍ"),
            ("Двойное ударение", "Double acute", "o\u030b", "ő"),
            ("Мягкий знак-разделитель", "Combining grapheme joiner", "a\u034f\u0301", "a\u034f\u0301"),
        ],
        "nfd": [
            ("Латинская é", "Latin e acute", "é", "e\u0301"),
            ("Латинская Å", "Latin A ring", "Å", "A\u030a"),
            ("Кароны", "Caron", "č", "c\u030c"),
            ("Макрон", "Macron", "ō", "o\u0304"),
            ("Кириллическая й", "Cyrillic short i", "й", "и\u0306"),
            ("Греческая омега", "Greek omega tonos", "ώ", "ω\u0301"),
            ("Хангыль без финали", "Hangul without final", "나", "\u1102\u1161"),
            ("Хангыль с финалью", "Hangul with final", "값", "\u1100\u1161\u11b9"),
            ("Японская кана", "Japanese kana", "ぎ", "き\u3099"),
            ("Вьетнамская буква", "Vietnamese letter", "ộ", "o\u0323\u0302"),
            ("Канонический порядок", "Canonical ordering", "a\u0300\u0323", "a\u0323\u0300"),
            ("Лигатура ﬀ", "Ligature ff", "ﬀ", "ﬀ"),
            ("Неразрывный пробел", "Nonbreaking space", "\u00a0", "\u00a0"),
            ("Составной знак с седилью", "Cedilla decomposition", "Ç", "C\u0327"),
            ("Ангстрем", "Angstrom decomposition", "Å", "A\u030a"),
            ("Двойная точка", "Diaeresis decomposition", "ü", "u\u0308"),
            ("Символ из плоскости 1", "Supplementary-plane symbol", "𐐷", "𐐷"),
            ("Последовательность флага", "Flag sequence", "🇪🇪", "🇪🇪"),
        ],
        "nfkc": [
            ("Полноширинный A", "Fullwidth A", "Ａ", "A"),
            ("Полноширинная цифра", "Fullwidth digit", "７", "7"),
            ("Обведённая цифра", "Circled digit", "①", "1"),
            ("Обведённое число", "Circled number", "⑩", "10"),
            ("Римская цифра", "Roman numeral", "Ⅳ", "IV"),
            ("Надстрочная двойка", "Superscript two", "²", "2"),
            ("Подстрочная цифра", "Subscript digit", "₃", "3"),
            ("Лигатура ffi", "Ligature ffi", "ﬃ", "ffi"),
            ("Микрознак", "Micro sign", "µ", "μ"),
            ("Неразрывный пробел", "Nonbreaking space", "\u00a0", " "),
            ("Узкий неразрывный пробел", "Narrow nonbreaking space", "\u202f", " "),
            ("Идеографический пробел", "Ideographic space", "\u3000", " "),
            ("Математическая жирная A", "Mathematical bold A", "𝐀", "A"),
            ("Математическая цифра", "Mathematical digit", "𝟠", "8"),
            ("Символ килограмма", "Kilogram symbol", "㎏", "kg"),
            ("Символ квадратного метра", "Square meter symbol", "㎡", "m2"),
            ("Дробь одна вторая", "Vulgar fraction one half", "½", "1⁄2"),
            ("Дробь три четверти", "Vulgar fraction three quarters", "¾", "3⁄4"),
            ("Многоточие", "Ellipsis", "…", "..."),
            ("Арабская лигатура лам-алиф", "Arabic lam-alef ligature", "ﻻ", "لا"),
            ("Полуширинная кана", "Halfwidth kana", "ｶﾞ", "ガ"),
            ("Торговый знак", "Trademark sign", "™", "TM"),
            ("Окружённая буква", "Circled letter", "Ⓐ", "A"),
            ("Скобочная цифра", "Parenthesized digit", "⑴", "(1)"),
            ("Знак градусов Цельсия", "Degree Celsius sign", "℃", "°C"),
            ("Перевёрнутый символ остаётся", "Inverted character remains", "¿", "¿"),
            ("Обычный острый знак", "Acute accent retained in composition", "e\u0301", "é"),
            ("Тонкий пробел", "Thin space", "\u2009", " "),
            ("Двойной восклицательный знак", "Double exclamation", "‼", "!!"),
        ],
        "nfkd": [
            ("Лигатура fi", "Ligature fi", "ﬁ", "fi"),
            ("Полуширинная кана декомпозиция", "Halfwidth kana decomposition", "ｶﾞ", "カ\u3099"),
            ("Ангстрем распадается", "Angstrom decomposes", "Å", "A\u030a"),
            ("Математическая курсивная a", "Mathematical italic a", "𝑎", "a"),
            ("Единица сантиметра", "Centimeter symbol", "㎝", "cm"),
            ("Римская цифра IX", "Roman numeral IX", "Ⅸ", "IX"),
            ("Дробь одна четверть", "Vulgar fraction one quarter", "¼", "1⁄4"),
            ("Обведённое число", "Circled number", "⑳", "20"),
            ("Надстрочный плюс", "Superscript plus", "⁺", "+"),
            ("Широкая пунктуация", "Fullwidth punctuation", "！", "!"),
            ("Латинская буква с двумя знаками", "Latin letter with two marks", "ấ", "a\u0302\u0301"),
            ("Символ Фаренгейта", "Degree Fahrenheit sign", "℉", "°F"),
            ("Тонкий пробел", "Thin space", "\u2009", " "),
            ("Скобочная буква", "Parenthesized letter", "⒝", "(b)"),
        ]
    }
    for form, entries in sets.items():
        for ru, en, value, expected in entries:
            add("unicode."+form, "normalization", form, ru, en, "unicode_text", value, "unicode_text", expected)


def number_cases():
    ranges = {
        "int64_fits": [
            ("Нулевая граница", "Zero", "0", True),
            ("Минус один", "Minus one", "-1", True),
            ("Максимум int64", "int64 maximum", "9223372036854775807", True),
            ("Выше int64", "Above int64", "9223372036854775808", False),
            ("Ниже максимума", "Below maximum", "9223372036854775806", True),
            ("Минимум int64", "int64 minimum", "-9223372036854775808", True),
            ("Ниже int64", "Below int64", "-9223372036854775809", False),
            ("Выше минимума", "Above minimum", "-9223372036854775807", True),
            ("Максимум int32", "int32 maximum", "2147483647", True),
            ("Минимум int32", "int32 minimum", "-2147483648", True),
            ("Вне int32", "Outside int32", "2147483648", True),
            ("Очень большое целое", "Very large integer", "1000000000000000000000000000000", False),
        ],
        "uint64_fits": [
            ("Нижний предел", "Lower bound", "0", True),
            ("Ниже нижнего предела", "Below lower bound", "-1", False),
            ("Единица", "One", "1", True),
            ("Максимум uint64", "uint64 maximum", "18446744073709551615", True),
            ("Выше uint64", "Above uint64", "18446744073709551616", False),
            ("Предмаксимум uint64", "Pre-maximum uint64", "18446744073709551614", True),
            ("Знаковая граница", "Signed maximum", "9223372036854775807", True),
            ("За знаковой границей", "Beyond signed range", "9223372036854775808", True),
            ("Отрицательное int64", "Negative int64", "-9223372036854775808", False),
            ("Максимум uint32", "uint32 maximum", "4294967295", True),
            ("Выше uint32", "Above uint32", "4294967296", True),
            ("Сверхбольшое целое", "Huge integer", "1000000000000000000000000000", False),
        ],
        "safe_integer": [
            ("Ноль", "Zero", "0", True),
            ("Минус один", "Minus one", "-1", True),
            ("Максимум безопасного диапазона", "Maximum safe integer", "9007199254740991", True),
            ("2 в степени 53", "2 to power 53", "9007199254740992", False),
            ("Потеря единицы", "Lost unit beyond 2^53", "9007199254740993", False),
            ("Предмаксимум", "Before safe maximum", "9007199254740990", True),
            ("Минимум безопасного диапазона", "Minimum safe integer", "-9007199254740991", True),
            ("Отрицательная граница", "Negative boundary", "-9007199254740992", False),
            ("Отрицательная потеря единицы", "Negative lost unit", "-9007199254740993", False),
            ("Выше минимума", "Above minimum", "-9007199254740990", True),
            ("Граница 32 бит", "32-bit boundary", "4294967296", True),
            ("Максимум int64", "int64 maximum", "9223372036854775807", False),
            ("Точно представимая степень 2 вне safe", "Exactly representable power outside safe range", "1152921504606846976", False),
            ("Десятичная граница", "Decimal threshold", "10000000000000000", False),
        ]
    }
    for operation, entries in ranges.items():
        for ru, en, value, expected in entries:
            add("number."+operation, "integer-range", operation.replace("_", "-"), ru, en, "integer", value, "boolean", expected)
    entries = [
        ("Десятичные десятые", "Decimal tenths", "0.1","0.2","0.3"),
        ("Сотые", "Hundredths", "0.01","0.09","0.1"),
        ("Перенос через целое", "Carry into integer", "0.999","0.001","1"),
        ("Разная шкала", "Unequal scale", "1.20","0.003","1.203"),
        ("Отмена знаков", "Opposite signs cancel", "-12.34","12.34","0"),
        ("Отрицательный итог", "Negative result", "-1.2","0.1","-1.1"),
        ("Два отрицательных", "Two negatives", "-0.1","-0.2","-0.3"),
        ("Большое целое и дробь", "Large integer plus fraction", "9007199254740993","0.1","9007199254740993.1"),
        ("Перенос через int64", "Carry beyond int64", "9223372036854775807","1","9223372036854775808"),
        ("Перенос через uint64", "Carry beyond uint64", "18446744073709551615","1","18446744073709551616"),
        ("Очень малая дробь", "Tiny fraction", "0.000000000000000001","0.000000000000000002","0.000000000000000003"),
        ("Несимметричное сокращение", "Asymmetric cancellation", "1000000000000000000.1","-1000000000000000000","0.1"),
        ("Удаление завершающих нулей", "Trailing zero normalization", "1.5000","0.5000","2"),
        ("Отрицательный ноль", "Negative zero", "-0.0","0.00","0"),
        ("Заём через нули", "Borrow across zeros", "1000","-0.001","999.999"),
        ("Заём отрицательного", "Negative borrow", "-1000","0.001","-999.999"),
        ("Длинное десятичное значение", "Long decimal", "0.123456789012345678901","0.000000000000000000009","0.12345678901234567891"),
        ("Длинный перенос", "Long carry", "999999999999999999999999","1","1000000000000000000000000"),
        ("Минимальное отличие", "Small residual", "1.0000000000000001","-1","0.0000000000000001"),
        ("Отрицательный остаток", "Negative residual", "1","-1.0000000000000001","-0.0000000000000001"),
        ("Ведущие нули", "Leading zeros", "00012.50","0000.50","13"),
        ("Нуль с высокой шкалой", "Zero with long scale", "0.000000000000000","123.45","123.45"),
        ("Перенос на границе центов", "Cent carry", "99.99","0.01","100"),
        ("Смешанные дроби", "Mixed fractions", "3.14159","2.71828","5.85987"),
        ("Сложение крупной суммы", "Large decimal sum", "12345678901234567890.12","98765432109876543210.88","111111111011111111101"),
        ("Отрицательное крупное значение", "Large negative decimal", "-999999999999.999","-0.001","-1000000000000"),
        ("Нулевой результат с нулями", "Zero after scaled cancellation", "0.00001","-0.00001000","0"),
        ("Двоично неточные десятичные", "Binary-inexact decimals", "0.7","0.1","0.8"),
        ("Пограничная дробь с 17 цифрами", "Seventeen-digit fraction", "0.99999999999999999","0.00000000000000001","1"),
        ("Высокая точность с целым", "High precision plus integer", "1000000000000000000","0.000000000000000001","1000000000000000000.000000000000000001"),
    ]
    for ru,en,a,b,expected in entries:
        add("number.decimal_add","decimal-arithmetic","exact",ru,en,"decimal_pair",[a,b],"decimal",expected)


def date_cases():
    gregorian = [
        ("Нижняя дата", "Lower date", "0001-01-01", True),
        ("Нулевой год", "Year zero", "0000-01-01", False),
        ("Верхняя дата", "Upper date", "9999-12-31", True),
        ("Год за границей", "Out-of-range year", "10000-01-01", False),
        ("Високосный 2000", "Leap year 2000", "2000-02-29", True),
        ("Невисокосный 1900", "Non-leap 1900", "1900-02-29", False),
        ("Невисокосный 2100", "Non-leap 2100", "2100-02-29", False),
        ("Високосный 2400", "Leap year 2400", "2400-02-29", True),
        ("Обычный високосный", "Ordinary leap year", "2024-02-29", True),
        ("Год после високосного", "Year after leap year", "2025-02-29", False),
        ("Тридцатое февраля", "February 30", "2024-02-30", False),
        ("Последний день февраля", "Last day of February", "2023-02-28", True),
        ("Последний день января", "Last day of January", "2024-01-31", True),
        ("Тридцать первое апреля", "April 31", "2024-04-31", False),
        ("Последний день апреля", "Last day of April", "2024-04-30", True),
        ("Тридцать первое июня", "June 31", "2024-06-31", False),
        ("Тридцать первое сентября", "September 31", "2024-09-31", False),
        ("Тридцать первое ноября", "November 31", "2024-11-31", False),
        ("Тридцать первое июля", "July 31", "2024-07-31", True),
        ("Тридцать первое августа", "August 31", "2024-08-31", True),
        ("Нулевой месяц", "Month zero", "2024-00-01", False),
        ("Месяц тринадцать", "Month thirteen", "2024-13-01", False),
        ("Нулевой день", "Day zero", "2024-05-00", False),
        ("День тридцать два", "Day thirty-two", "2024-05-32", False),
        ("Месяц без ведущего нуля", "Unpadded month", "2024-1-01", False),
        ("День без ведущего нуля", "Unpadded day", "2024-01-1", False),
        ("Ведущий пробел", "Leading whitespace", " 2024-01-01", False),
        ("Завершающий пробел", "Trailing whitespace", "2024-01-01 ", False),
        ("Сжатый формат", "Compact representation", "20240101", False),
        ("Дробный разделитель", "Slash delimiter", "2024/01/01", False),
        ("Неделя ISO вне профиля", "ISO week outside profile", "2024-W01-1", False),
        ("Порядковая дата вне профиля", "Ordinal date outside profile", "2024-001", False),
        ("Полноширинные цифры", "Fullwidth digits", "２０２４-０１-０１", False),
        ("Историческая дата", "Proleptic historical date", "1582-10-10", True),
        ("Год 4", "Leap year four", "0004-02-29", True),
        ("Год 100", "Century year", "0100-02-29", False),
        ("Год 400", "Four-century year", "0400-02-29", True),
        ("Пустая дата", "Empty date", "", False),
        ("Расширенный знак года", "Signed year", "+2024-01-01", False),
        ("Символ минуса Unicode", "Unicode minus sign", "2024−01−01", False),
    ]
    timestamps = [
        ("UTC в полночь", "UTC midnight", "2024-01-01T00:00:00Z", True),
        ("Последняя секунда дня", "Last second of day", "2024-01-01T23:59:59Z", True),
        ("Час 24", "Hour 24", "2024-01-01T24:00:00Z", False),
        ("Минута 60", "Minute 60", "2024-01-01T00:60:00Z", False),
        ("Високосная секунда вне профиля", "Leap second outside profile", "2016-12-31T23:59:60Z", False),
        ("Одна цифра дроби секунды", "Single fractional digit", "2024-01-01T00:00:00.1Z", True),
        ("Дробные наносекунды", "Nanosecond fraction", "2024-01-01T00:00:00.123456789Z", True),
        ("Пустая дробная часть", "Empty fractional part", "2024-01-01T00:00:00.Z", False),
        ("Десятичная запятая", "Comma fractional separator", "2024-01-01T00:00:00,1Z", False),
        ("Зона плюс ноль", "Positive zero offset", "2024-01-01T00:00:00+00:00", True),
        ("Неизвестный локальный сдвиг", "Unknown local offset syntax", "2024-01-01T00:00:00-00:00", True),
        ("Сдвиг на 30 минут", "Half-hour offset", "2024-01-01T00:00:00+05:30", True),
        ("Сдвиг на 45 минут", "Quarter-hour offset", "2024-01-01T00:00:00+05:45", True),
        ("Отрицательный сдвиг", "Negative offset", "2024-01-01T00:00:00-03:30", True),
        ("Синтаксический максимум сдвига", "Syntactic maximum offset", "2024-01-01T00:00:00+23:59", True),
        ("Сдвиг 24 часа", "Offset hour 24", "2024-01-01T00:00:00+24:00", False),
        ("Минута сдвига 60", "Offset minute 60", "2024-01-01T00:00:00+01:60", False),
        ("Сдвиг без двоеточия", "Offset without colon", "2024-01-01T00:00:00+0100", False),
        ("Зона отсутствует", "Missing zone", "2024-01-01T00:00:00", False),
        ("Строчный t вне профиля", "Lowercase t outside profile", "2024-01-01t00:00:00Z", False),
        ("Строчный z вне профиля", "Lowercase z outside profile", "2024-01-01T00:00:00z", False),
        ("Пробел вместо T", "Space instead of T", "2024-01-01 00:00:00Z", False),
        ("Високосная дата", "Valid leap date", "2024-02-29T12:34:56Z", True),
        ("Невалидная дата", "Invalid leap date", "2023-02-29T12:34:56Z", False),
        ("Отсутствуют секунды", "Missing seconds", "2024-01-01T12:34Z", False),
        ("Одна цифра часа", "Unpadded hour", "2024-01-01T1:00:00Z", False),
        ("Обозначение GMT вне профиля", "GMT outside profile", "2024-01-01T00:00:00GMT", False),
        ("Имя часового пояса вне профиля", "Named zone outside profile", "2024-01-01T00:00:00Europe/Tallinn", False),
        ("Пробел в конце", "Trailing whitespace", "2024-01-01T00:00:00Z ", False),
        ("Пустая строка", "Empty timestamp", "", False),
        ("Нижняя дата UTC", "Lower date UTC", "0001-01-01T00:00:00Z", True),
        ("Верхняя дата UTC", "Upper date UTC", "9999-12-31T23:59:59Z", True),
        ("Длинная дробь", "Long fractional part", "2024-01-01T00:00:00.000000000000000001Z", True),
        ("Unicode-цифры", "Unicode digits", "2024-01-01T０１:00:00Z", False),
    ]
    for ru,en,value,expected in gregorian:
        add("date.gregorian","calendar","gregorian",ru,en,"date",value,"boolean",expected)
    for ru,en,value,expected in timestamps:
        add("date.rfc3339_subset","timestamp","rfc3339",ru,en,"timestamp",value,"boolean",expected)


def format_cases():
    syntax = [
        ("Пустой объект", "Empty object", '{}', True),
        ("Пустой массив", "Empty array", '[]', True),
        ("Корневая строка", "Root string", '"a"', True),
        ("Корневое число", "Root number", '0', True),
        ("Корневое null", "Root null", 'null', True),
        ("Корневой true", "Root true", 'true', True),
        ("Корневой false", "Root false", 'false', True),
        ("Ведущие нули", "Leading zeros", '01', False),
        ("Знак плюс", "Leading plus", '+1', False),
        ("Отрицательный ноль", "Negative zero", '-0', True),
        ("Отрицательный ноль с дробью", "Negative zero fraction", '-0.0', True),
        ("Дробь без целой части", "Missing integral part", '.1', False),
        ("Дробь без дробной части", "Missing fraction", '1.', False),
        ("Экспонента со знаком", "Signed exponent", '1E+3', True),
        ("Пустая экспонента", "Empty exponent", '1e', False),
        ("Экспонента без цифр после знака", "Exponent sign without digits", '1e-', False),
        ("Числовой NaN", "NaN token", 'NaN', False),
        ("Числовая бесконечность", "Infinity token", 'Infinity', False),
        ("Отрицательная бесконечность", "Negative infinity token", '-Infinity', False),
        ("Шестнадцатеричное число", "Hexadecimal number", '0x10', False),
        ("Завершающая запятая объекта", "Object trailing comma", '{"a":1,}', False),
        ("Завершающая запятая массива", "Array trailing comma", '[1,]', False),
        ("Имя без кавычек", "Unquoted member name", '{a:1}', False),
        ("Одинарные кавычки", "Single quotes", "{'a':1}", False),
        ("Комментарий", "Comment", '{"a":1 /* x */}', False),
        ("Два корня", "Two root values", '{} []', False),
        ("Незакрытая строка", "Unclosed string", '"abc', False),
        ("Незакрытый массив", "Unclosed array", '[1', False),
        ("Незакрытый объект", "Unclosed object", '{"a":1', False),
        ("Пропущенное двоеточие", "Missing colon", '{"a" 1}', False),
        ("Пропущенная запятая", "Missing comma", '[1 2]', False),
        ("Неизвестная escape-последовательность", "Unknown escape", r'"\q"', False),
        ("Невалидная Unicode escape", "Invalid Unicode escape", r'"\u00G0"', False),
        ("Сырая новая строка", "Raw newline in string", '"a\nb"', False),
        ("Сырой нулевой символ", "Raw NUL in string", '"a\x00b"', False),
        ("Экранированный NUL", "Escaped NUL", r'"\u0000"', True),
        ("Пустой ввод", "Empty input", '', False),
        ("Только whitespace", "Whitespace-only input", ' \t\r\n', False),
        ("Разрешённые пробелы", "Allowed whitespace", ' \r\n\t [1, true] \t', True),
        ("Неразрывный пробел вне строки", "Nonbreaking space outside string", '\u00a0{}', False),
        ("Повтор ключа синтаксически допустим", "Duplicate names syntactically valid", '{"a":1,"a":2}', True),
        ("Unicode непосредственно", "Direct Unicode", '"Привет 🌍"', True),
        ("Надстрочные цифры в числе", "Non-ASCII numeric token", '１２', False),
        ("Массив смешанных типов", "Mixed-type array", '[null,true,false,0,""]', True),
    ]
    unique = [
        ("Повтор имени", "Repeated name", '{"x":1,"x":2}', False),
        ("Разные имена", "Distinct names", '{"x":1,"y":1}', True),
        ("Регистр имён", "Case-sensitive names", '{"a":1,"A":2}', True),
        ("Экранированное то же имя", "Equivalent escaped name", r'{"a":1,"\u0061":2}', False),
        ("Разные уровни объекта", "Different object levels", '{"a":{"a":1}}', True),
        ("Два объекта массива", "Separate array objects", '[{"a":1},{"a":2}]', True),
        ("Повтор во вложенном объекте", "Nested repeated name", '{"a":{"b":1,"b":2}}', False),
        ("Пустое имя дважды", "Duplicate empty name", '{"":0,"":1}', False),
        ("Канонически эквивалентные, но разные ключи", "Canonically equivalent distinct names", '{"é":1,"e\u0301":2}', True),
        ("Экранированная косая черта", "Equivalent escaped slash", r'{"a/b":1,"a\/b":2}', False),
        ("Повтор имени внутри массива", "Duplicate in array member", '[{"z":0,"z":0}]', False),
        ("Корневая строка", "Scalar root", '"x"', True),
        ("Ключ с пробелом отличается", "Whitespace in key is significant", '{"a":1,"a ":2}', True),
    ]
    strings = [
        ("Кавычки", "Escaped quote", r'"\""', '"'),
        ("Обратная косая черта", "Escaped backslash", r'"\\"', '\\'),
        ("Косая черта", "Escaped slash", r'"\/"', '/'),
        ("Новая строка", "Escaped line feed", r'"\n"', '\n'),
        ("Возврат каретки", "Escaped carriage return", r'"\r"', '\r'),
        ("Табуляция", "Escaped tab", r'"\t"', '\t'),
        ("Backspace", "Escaped backspace", r'"\b"', '\b'),
        ("Form feed", "Escaped form feed", r'"\f"', '\f'),
        ("Нулевой символ", "Escaped NUL", r'"\u0000"', '\0'),
        ("Unicode BMP", "BMP escape", r'"\u20ac"', '€'),
        ("Суррогатная пара", "Surrogate pair", r'"\ud83d\ude00"', '😀'),
        ("Буквальная escape-строка", "Literal escape sequence", r'"\\u0061"', r'\u0061'),
        ("Комбинированные escape", "Combined escapes", r'"a\n\tb"', 'a\n\tb'),
        ("Пустая строка", "Empty string", '""', ''),
    ]
    csv_cases = [
        ("Две колонки", "Two columns", "a,b\r\n1,2\r\n", [["a","b"],["1","2"]]),
        ("Пустое поле", "Empty field", "a,,c\r\n", [["a","","c"]]),
        ("Последнее пустое поле", "Trailing empty field", "a,\r\n", [["a",""]]),
        ("Начальное пустое поле", "Leading empty field", ",a\r\n", [["","a"]]),
        ("Запятая внутри кавычек", "Quoted comma", '"a,b",c\r\n', [["a,b","c"]]),
        ("Кавычка внутри поля", "Escaped quote", '"a""b",c\r\n', [['a"b',"c"]]),
        ("Перенос внутри поля", "Quoted CRLF", '"a\r\nb",c\r\n', [["a\r\nb","c"]]),
        ("Отсутствие финального CRLF", "No final CRLF", "a,b", [["a","b"]]),
        ("Пустое поле в кавычках", "Quoted empty field", '"",x\r\n', [["","x"]]),
        ("Пробелы значимы", "Significant whitespace", " a ,b \r\n", [[" a ","b "]]),
        ("Текстовый ноль", "Preserved leading zeros", "001,000\r\n", [["001","000"]]),
        ("Текстовые null и true", "Textual null and true", "null,true\r\n", [["null","true"]]),
        ("Крупное целое как строка", "Large integer as text", "9007199254740993,0.10\r\n", [["9007199254740993","0.10"]]),
        ("Два разделителя", "Two delimiters", ",,\r\n", [["","",""]]),
        ("Кириллица", "Cyrillic text", "имя,город\r\nА,Б\r\n", [["имя","город"],["А","Б"]]),
        ("Unicode-комбинация", "Decomposed Unicode text", "e\u0301,é\r\n", [["e\u0301","é"]]),
    ]
    for ru,en,value,expected in syntax:
        add("json.valid","json","syntax",ru,en,"json_text",value,"boolean",expected)
    for ru,en,value,expected in unique:
        add("json.unique_keys","json","unique-keys",ru,en,"json_text",value,"boolean",expected)
    for ru,en,value,expected in strings:
        add("json.decode_string","json","string-escape",ru,en,"json_text",value,"text",expected)
    for ru,en,value,expected in csv_cases:
        add("csv.rows","csv","rows",ru,en,"csv_text",value,"rows",expected)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    unicode_cases()
    number_cases()
    date_cases()
    format_cases()
    errors = validate_cases(cases)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    expected_files = {}
    for category in sorted(counters):
        subset = [case for case in cases if case["category"] == category]
        for offset in range(0,len(subset),25):
            path = ROOT / "data" / category / f"{offset//25+1:03d}.jsonl"
            expected_files[path] = "".join(canonical(case)+"\n" for case in subset[offset:offset+25])
    if args.write:
        for path, content in expected_files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Refusing overwrite of established shard: {path}")
            path.write_text(content, encoding="utf-8", newline="\n")
    else:
        for path, content in expected_files.items():
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Seed shard differs: {path}")
    print(f"Verified: {len(cases)}; {dict(counters)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
