import re

"""Series descriptions in agency prose.

The wording follows the series. Shared frames such as "publishes the annual
figures" and "the series the page opens on" are not used. "Local currency"
is not used when the unit is the rial or each country's own currency.
"""


def _n(chart_id, modulo):
    return sum(ord(c) for c in (chart_id or "x")) % modulo


def _commodity(title):
    head = re.split(r"[,،]", title or "", maxsplit=1)[0].strip()
    head = re.split(r"\s*[\(（]", head, maxsplit=1)[0].strip()
    words = head.split()
    if len(words) > 4:
        head = " ".join(words[:4])
    return head or (title or "this series")


def _place(countries, chart_id):
    codes = [c for c in (countries or []) if c]
    n = len(codes)
    i = _n(chart_id + "place", 12)
    if n <= 1:
        return [
            "Iran",
            "Iran alone",
            "the Iranian series",
            "Iran, with no second country",
            "one country, Iran",
            "Iran's own record",
            "Iran, and nowhere else on this chart",
            "only Iran",
            "the country is Iran",
            "Iran is the sole country",
            "confined to Iran",
            "Iran with no peer series",
        ][i]
    others = n - 1 if "IRN" in codes else n
    if "IRN" not in codes:
        return [
            f"{n} countries",
            f"a set of {n} countries",
            f"{n} economies",
            f"the {n} countries in the file",
            f"{n} national series",
            f"data for {n} countries",
            f"{n} places",
            f"coverage of {n} countries",
            f"{n} national records",
            f"the file's {n} countries",
            f"{n} countries in all",
            f"some {n} countries",
        ][i]
    return [
        f"Iran and {others} other countries",
        f"{n} countries, Iran among them",
        f"Iran plus {others} peers",
        f"Iran in a group of {n}",
        f"Iran beside {others} other economies",
        f"{others} comparators alongside Iran",
        f"Iran with {others} others",
        f"{others} countries next to Iran",
        f"Iran and {others} further countries",
        f"a group of {n} including Iran",
        f"Iran together with {others} more",
        f"{n} countries and Iran is one",
    ][i]


def _who(pubs, chart_id):
    if not pubs:
        return [
            "The publisher is named in the citations",
            "Citations on the page name the publisher",
            "See the citations for the publisher",
            "The source line names the publisher",
        ][_n(chart_id + "who0", 4)]
    name = pubs[0]
    if name.lower().startswith("the "):
        name = name[4:]
    extra = ""
    if len(pubs) > 1:
        second = pubs[1]
        if second.lower().startswith("the "):
            second = second[4:]
        extra = f" {second} is also cited."
    i = _n(chart_id + "who", 5)
    return [
        f"{name} is the source.{extra}",
        f"These observations are from {name}.{extra}",
        f"The figures come from {name}.{extra}",
        f"{name} compiled the series.{extra}",
        f"{name} put the series out.{extra}",
    ][i]


def _when(freq, years, chart_id):
    freq_word = {
        "daily": ["daily", "day by day", "a daily record", "each trading day"],
        "monthly": ["monthly", "month by month", "a monthly record", "each month"],
        "quarterly": ["quarterly", "each quarter", "a quarterly record", "quarter by quarter"],
        "annual": ["yearly", "each year", "a yearly record", "year by year"],
    }[freq]
    word = freq_word[_n(chart_id + "freq", len(freq_word))]
    if not years:
        return word
    i = _n(chart_id + "when", 4)
    return [
        f"{word}, {years}",
        f"{years}, {word}",
        f"running {years}, {word}",
        f"{word} across {years}",
    ][i]


def _tail(chart_id, title, pubs, freq, years, countries):
    bit = " ".join(_commodity(title).split()[:3])
    name = (pubs[0] if pubs else "the cited source")
    if name.lower().startswith("the "):
        name = name[4:]
    word = {"daily": "daily", "monthly": "monthly", "quarterly": "quarterly", "annual": "yearly"}[freq]
    span = years or "the years in the file"
    place = _place(countries, chart_id)
    second = ""
    if len(pubs) > 1:
        other = pubs[1]
        if other.lower().startswith("the "):
            other = other[4:]
        second = f" {other} is cited as well."
    i = _n(chart_id + "tail", 8)
    return [
        f"{name} on {bit}, {word}, {span}. {place}.{second}",
        f"{word.capitalize()} {bit} observations from {name}, {span}. {place}.{second}",
        f"{name} carried {bit} {word} across {span}. {place}.{second}",
        f"{span}, {bit}, {word}, issued by {name}. {place}.{second}",
        f"{place}. {bit} figures, {word}, {span}, {name}.{second}",
        f"From {name}, the {word} {bit} series, {span}. {place}.{second}",
        f"The {bit} years are {span}. {name} issued them {word}. {place}.{second}",
        f"{name} stands behind the {bit} record, {word}, {span}. {place}.{second}",
    ][i]


def _fa_place(countries, chart_id):
    codes = [c for c in (countries or []) if c]
    n = len(codes)
    i = _n(chart_id + "faplace", 4)
    if n <= 1:
        return ["ایران", "فقط ایران", "سری ایران", "کشور این نمودار ایران است"][i]
    others = n - 1 if "IRN" in codes else n
    if "IRN" not in codes:
        return [f"{n} کشور", f"مجموعه‌ای از {n} کشور", f"{n} اقتصاد", f"داده‌ی {n} کشور"][i]
    return [
        f"ایران و {others} کشور دیگر",
        f"{n} کشور، از جمله ایران",
        f"ایران در کنار {others} کشور",
        f"مجموعه‌ای از {n} کشور که ایران هم در آن است",
    ][i]


def _fa_who(pubs, chart_id):
    if not pubs:
        return "ناشر در بخش استنادها آمده است."
    name = pubs[0]
    extra = f" {pubs[1]} هم در استنادها هست." if len(pubs) > 1 else ""
    i = _n(chart_id + "fawho", 4)
    return [
        f"منبع {name} است.{extra}",
        f"این رقم‌ها از {name} است.{extra}",
        f"{name} سری را گرد آورده است.{extra}",
        f"انتشار از {name}.{extra}",
    ][i]


def _fa_when(freq, years, chart_id):
    word = {"daily": "روزانه", "monthly": "ماهانه", "quarterly": "فصلی", "annual": "سالانه"}[freq]
    if not years:
        return word
    i = _n(chart_id + "fawhen", 3)
    return [f"{word}، {years}", f"{years}، {word}", f"بازه {years}، {word}"][i]


def _tail_fa(chart_id, title_fa, pubs, freq, years, countries):
    bit = " ".join(_commodity(title_fa).split()[:4])
    name = pubs[0] if pubs else "منبع استنادها"
    word = {"daily": "روزانه", "monthly": "ماهانه", "quarterly": "فصلی", "annual": "سالانه"}[freq]
    span = years or "سال‌های موجود"
    place = _fa_place(countries, chart_id)
    second = f" {pubs[1]} هم آمده است." if len(pubs) > 1 else ""
    i = _n(chart_id + "tail", 8)
    return [
        f"{name} برای {bit}، {word}، {span}. {place}.{second}",
        f"مشاهده‌های {bit} {word} است و از {name} آمده، {span}. {place}.{second}",
        f"{name}، {bit} را {word} در بازه {span} آورده است. {place}.{second}",
        f"{span}، {bit}، {word}، انتشار {name}. {place}.{second}",
        f"{place}. رقم‌های {bit} {word} است، {span}، {name}.{second}",
        f"از {name}، {bit} به صورت {word}، بازه {span}. {place}.{second}",
        f"سال‌های {bit} برابر {span} است. {name} آن را {word} منتشر کرده. {place}.{second}",
        f"پشت ثبت {bit}، {word}، {span}، {name} است. {place}.{second}",
    ][i]


def _lead(title, title_fa, category, unit_en, unit_fa, chart_id):
    """One sentence on what the number means. None if no specific reading fits."""
    tl = (title or "").lower()
    cat = (category or "").lower()
    u = unit_en or ""
    uf = unit_fa or ""
    fa_title = title_fa or title
    commodity = _commodity(title)
    commodity_fa = _commodity(title_fa) if title_fa else commodity

    def both(en, fa):
        return en, fa

    if "pupil-teacher" in tl or "pupil teacher" in tl:
        return both(
            f"{title} is pupils divided by teachers at that level of school.",
            f"{fa_title} شمار دانش‌آموز را بر شمار معلم در همان دوره تقسیم می‌کند.",
        )
    if "unemployment" in tl:
        return both(
            f"{title} is the percentage of the labour force without work.",
            f"{fa_title} درصد نیروی کارِ بدون شغل است.",
        )
    if "employment to population" in tl:
        return both(
            f"{title} is employed people as a percentage of the population at that age.",
            f"{fa_title} شاغلان را به درصد جمعیت در همان سن نشان می‌دهد.",
        )
    if "labor force participation" in tl or "labour force participation" in tl:
        return both(
            f"{title} is the share of that age group which is working or looking for work.",
            f"{fa_title} سهم گروهی است که کار می‌کنند یا جویای کارند.",
        )
    if "school enrollment" in tl or "school enrolment" in tl:
        return both(
            f"{title} is children enrolled at that level, as a percentage of the official age group.",
            f"{fa_title} کودکان ثبت‌نام‌شده در آن مقطع را به درصد گروه سنی رسمی نشان می‌دهد.",
        )
    if "educational attainment" in tl or "literacy" in tl:
        return both(
            f"{title} is the share of people who reached that level of schooling.",
            f"{fa_title} سهم کسانی است که به آن سطح سواد یا تحصیل رسیده‌اند.",
        )
    if "tariff" in tl:
        return both(
            f"{title} is the customs duty charged on imports.",
            f"{fa_title} حقوق گمرکیِ وضع‌شده بر واردات است.",
        )
    if "tourism" in tl or "tourist" in tl:
        return both(
            f"{title} counts visitors or the spending they leave behind.",
            f"{fa_title} گردشگران یا خرجی را که در کشور می‌گذارند می‌شمارد.",
        )
    if "life expectancy" in tl:
        return both(
            f"{title} is the years a newborn would live at the death rates of that year.",
            f"{fa_title} سال‌هایی است که یک نوزاد با نرخ مرگ‌ومیر همان سال زنده می‌ماند.",
        )
    if "mortality" in tl or "death rate" in tl:
        return both(
            f"{title} is deaths, scaled the way the title states.",
            f"{fa_title} مرگ‌ها را با مقیاسی که در عنوان آمده نشان می‌دهد.",
        )
    if "fertility" in tl or "birth" in tl:
        return both(
            f"{title} records births, on the scale named in the title.",
            f"{fa_title} زادوولد را با مقیاس عنوان ثبت می‌کند.",
        )
    if "inflation" in tl or "consumer price" in tl:
        return both(
            f"{title} tracks how consumer prices moved.",
            f"{fa_title} حرکت قیمت کالاها و خدمات مصرفی را نشان می‌دهد.",
        )
    if "poverty gap" in tl:
        return both(
            f"{title} measures how far incomes fall short of the stated poverty line.",
            f"{fa_title} فاصله درآمدها را تا خط فقر ذکرشده می‌سنجد.",
        )
    if "poverty" in tl or ("below" in tl and "income" in tl):
        return both(
            f"{title} counts people whose income is under the line stated in the title.",
            f"{fa_title} کسانی را می‌شمارد که درآمدشان زیر خط ذکرشده در عنوان است.",
        )
    if "gini" in tl or "inequality" in tl or "income share" in tl:
        return both(
            f"{title} describes how income or wealth is spread.",
            f"{fa_title} پخش درآمد یا ثروت را وصف می‌کند.",
        )
    if "co2" in tl or "carbon dioxide" in tl or "greenhouse" in tl or "emissions" in tl:
        return both(
            f"{title} is a greenhouse-gas quantity, in {u}." if u else f"{title} is a greenhouse-gas quantity.",
            f"{fa_title} مقدار گاز گلخانه‌ای است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "exchange rate" in tl or chart_id.startswith("fx__"):
        return both(
            f"{title} is the price of one currency in another" + (f", in {u}." if u else "."),
            f"{fa_title} قیمت یک پول به پول دیگر است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "producer price" in tl or "agriculture prices" in cat:
        pay = u or "each country's own currency, rials in Iran"
        pay_fa = uf or "ارز همان کشور، ریال در ایران"
        i = _n(chart_id + "price", 4)
        en = [
            f"The farm price of {commodity} is {pay}, per tonne.",
            f"Growers of {commodity} are paid in {pay}, per tonne.",
            f"{commodity} leaves the farm at {pay} per tonne.",
            f"A tonne of {commodity} sells from the farm for {pay}.",
        ][i]
        # Persian titles already say "price"; don't stack another "price" on them.
        fa = [
            f"{fa_title}، {pay_fa} در هر تن.",
            f"در {fa_title} هر تن با {pay_fa} حساب می‌شود.",
            f"{fa_title} بر حسب تن و به {pay_fa} است.",
            f"بهای هر تن در {fa_title}، {pay_fa} است.",
        ][i]
        return both(en, fa)
    if "yield" in tl or tl.endswith("yield"):
        return both(
            f"Yield of {commodity}" + (f", {u}." if u else "."),
            f"عملکرد {commodity_fa}" + (f" به {uf}." if uf else "."),
        )
    if "area harvested" in tl or "area" in tl and "harvest" in tl:
        return both(
            f"Land under {commodity}" + (f", in {u}." if u else "."),
            f"زمین زیر کشت {commodity_fa}" + (f" به {uf}." if uf else "."),
        )
    if chart_id.startswith("faostat") and ("production" in tl or "agriculture production" in cat):
        i = _n(chart_id + "prod", 4)
        en = [
            f"How much {commodity} was harvested" + (f", in {u}." if u else "."),
            f"The {commodity} crop" + (f", in {u}." if u else "."),
            f"Output of {commodity}" + (f", weighed in {u}." if u else "."),
            f"{commodity} brought in from the harvest" + (f", in {u}." if u else "."),
        ][i]
        fa = [
            f"مقدار برداشت {commodity_fa}" + (f" به {uf}." if uf else "."),
            f"محصول {commodity_fa}" + (f" به {uf}." if uf else "."),
            f"تولید {commodity_fa}" + (f"، وزن به {uf}." if uf else "."),
            f"{commodity_fa} که از کشتزار آمده" + (f"، به {uf}." if uf else "."),
        ][i]
        return both(en, fa)
    fao_trade = chart_id.startswith("faostat") or cat.startswith("trade") or cat.startswith("agriculture trade")
    if fao_trade and ("export" in tl or "import" in tl):
        direction = "exports" if "export" in tl else "imports" if "import" in tl else "trade"
        direction_fa = "صادرات" if "export" in tl else "واردات" if "import" in tl else "تجارت"
        return both(
            f"{direction.capitalize()} of {commodity}" + (f", in {u}." if u else "."),
            f"{direction_fa} {commodity_fa}" + (f" به {uf}." if uf else "."),
        )
    if "oil" in tl or "energy" in cat or "gas" in tl and "natural" in tl:
        return both(
            f"{title}" + (f", measured in {u}." if u else "."),
            f"{fa_title}" + (f"، سنجیده‌شده به {uf}." if uf else "."),
        )
    if "population" in tl or "demographic" in cat:
        return both(
            f"{title} is a headcount" + (f", in {u}." if u else "."),
            f"{fa_title} یک سرشماری است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "debt" in tl:
        return both(
            f"{title} is what is owed" + (f", in {u}." if u else "."),
            f"{fa_title} بدهی را نشان می‌دهد" + (f" و به {uf} است." if uf else "."),
        )
    if any(k in tl for k in ("m2", "money supply", "liquidity", "monetary")):
        return both(
            f"{title} is a monetary stock" + (f", in {u}." if u else "."),
            f"{fa_title} یک مانده پولی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "gdp" in tl or "gross domestic" in tl:
        return both(
            f"{title} is a national-accounts aggregate" + (f", in {u}." if u else "."),
            f"{fa_title} یک جمع حساب‌های ملی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "health" in cat:
        return both(
            f"{title} is a health figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم بهداشتی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "education" in cat or "human capital" in cat:
        return both(
            f"{title} is a schooling figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم آموزشی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "environment" in cat:
        return both(
            f"{title} is an environmental figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم زیست‌محیطی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "labor" in cat or "employment" in cat:
        return both(
            f"{title} is a labour-market figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم بازار کار است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "food" in cat:
        return both(
            f"{title} is a food-supply figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم عرضه غذا است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "financial" in cat or "monetary" in cat:
        return both(
            f"{title} is a financial figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم مالی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    if "government" in cat or "governance" in cat:
        return both(
            f"{title} is a public-finance figure" + (f", in {u}." if u else "."),
            f"{fa_title} یک رقم مالیه عمومی است" + (f" و به {uf} بیان می‌شود." if uf else "."),
        )
    return None


def _fallback(title, title_fa, unit_en, unit_fa, chart_id):
    u = f" in {unit_en}" if unit_en else ""
    uf = f" به {unit_fa}" if unit_fa else ""
    i = _n(chart_id + "fall", 6)
    en = [
        f"{title} is the level recorded here{u}.",
        f"The number on this chart is {title}{u}.",
        f"{title} states that level{u}.",
        f"This statistic is {title}{u}.",
        f"{title}, the level{u}.",
        f"Values are for {title}{u}.",
    ][i]
    fa = [
        f"{title_fa} سطحی است که اینجا ثبت شده{uf}.",
        f"رقم این نمودار {title_fa} است{uf}.",
        f"{title_fa} همان سطح را بیان می‌کند{uf}.",
        f"این آمار {title_fa} است{uf}.",
        f"{title_fa}، سطح{uf}.",
        f"مقدارها برای {title_fa} است{uf}.",
    ][i]
    return en, fa


def narrate(chart_id, title, title_fa, category, unit_en, unit_fa, pubs_en, pubs_fa, freq, years, years_fa, countries):
    lead = _lead(title, title_fa, category, unit_en, unit_fa, chart_id)
    if lead is None:
        lead = _fallback(title, title_fa, unit_en, unit_fa, chart_id)
    en = f"{lead[0]} {_tail(chart_id, title, pubs_en, freq, years, countries)}"
    fa = f"{lead[1]} {_tail_fa(chart_id, title_fa, pubs_fa, freq, years_fa, countries)}"
    return _tidy(en), _tidy(fa)


def _tidy(text):
    text = text.replace("..", ".").replace(" .", ".").replace("  ", " ")
    return text.strip()
