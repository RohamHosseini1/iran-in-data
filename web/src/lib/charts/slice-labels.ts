/**
 * Dropdown text for the breakdown pages (province, class, sector, age).
 * The CSV keeps the source wording. Only the label shown on the page changes.
 */

const PROVINCE_FA: Record<string, string> = {
  alborz: "البرز",
  ardebil: "اردبیل",
  booshehr: "بوشهر",
  "chaharmahal and bakhtiari": "چهارمحال و بختیاری",
  "eastern azerbaijan": "آذربایجان شرقی",
  esfahan: "اصفهان",
  fars: "فارس",
  ghazvin: "قزوین",
  ghom: "قم",
  gillan: "گیلان",
  golestan: "گلستان",
  hamedan: "همدان",
  hormozgan: "هرمزگان",
  ilam: "ایلام",
  kerman: "کرمان",
  kermanshah: "کرمانشاه",
  khoozestan: "خوزستان",
  "kohgilooyeh and booyerahmad": "کهگیلویه و بویراحمد",
  kurdistan: "کردستان",
  lorestan: "لرستان",
  markazi: "مرکزی",
  mazandaran: "مازندران",
  "north khorassan": "خراسان شمالی",
  "razavi khorassan": "خراسان رضوی",
  semnan: "سمنان",
  "sistan and baloochestan": "سیستان و بلوچستان",
  "south khorassan": "خراسان جنوبی",
  tehran: "تهران",
  "western azerbaijan": "آذربایجان غربی",
  yazd: "یزد",
  zanjan: "زنجان",
};

function place(raw: string, locale: "en" | "fa"): string {
  const cleaned = raw.replace(/\.+$/g, "").replace(/\s+/g, " ").trim();
  if (locale === "en") return cleaned;
  if (/[\u0600-\u06FF]/.test(cleaned)) return cleaned;
  return PROVINCE_FA[cleaned.toLowerCase()] ?? cleaned;
}

const PREFIXES: { pattern: RegExp; label: (place: string, locale: "en" | "fa") => string }[] = [
  {
    pattern: /^Average household size,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، میانگین اندازه خانوار (نفر)`
        : `${place(p, "en")}, average household size (persons)`,
  },
  {
    pattern: /^Sex ratio males per 100 females,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، نسبت جنسی (مرد به ازای ۱۰۰ زن)`
        : `${place(p, "en")}, males per 100 females`,
  },
  {
    pattern: /^Bank loans to deposits ratio pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، نسبت تسهیلات به سپرده (درصد)`
        : `${place(p, "en")}, loans to deposits (percent)`,
  },
  {
    pattern: /^Capital expenditure share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم اعتبارات عمرانی (درصد)`
        : `${place(p, "en")}, capital-expenditure share (percent)`,
  },
  {
    pattern: /^Current expenditure share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم اعتبارات جاری (درصد)`
        : `${place(p, "en")}, current-expenditure share (percent)`,
  },
  {
    pattern: /^Foreign investment value thousand usd,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سرمایه‌گذاری خارجی (هزار دلار)`
        : `${place(p, "en")}, foreign investment (thousand US$)`,
  },
  {
    pattern: /^Gdp per capita excl oil thousand rial,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، تولید ناخالص داخلی سرانه بدون نفت (هزار ریال)`
        : `${place(p, "en")}, non-oil GDP per capita (thousand rials)`,
  },
  {
    pattern: /^Industrial production value share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم ارزش تولید صنعتی (درصد)`
        : `${place(p, "en")}, industrial production share (percent)`,
  },
  {
    pattern: /^Industrial workshop count share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم تعداد کارگاه صنعتی (درصد)`
        : `${place(p, "en")}, industrial workshop share (percent)`,
  },
  {
    pattern: /^Insurance claims paid share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم خسارت پرداختی بیمه (درصد)`
        : `${place(p, "en")}, insurance claims paid (percent)`,
  },
  {
    pattern: /^Insurance premium per capita million rial,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، حق بیمه سرانه (میلیون ریال)`
        : `${place(p, "en")}, insurance premium per capita (million rials)`,
  },
  {
    pattern: /^Insurance premium written share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم حق بیمه صادره (درصد)`
        : `${place(p, "en")}, insurance premium written (percent)`,
  },
  {
    pattern: /^Mine production value share pct,\s*(.+)$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${place(p, "fa")}، سهم ارزش تولید معدن (درصد)`
        : `${place(p, "en")}, mine production share (percent)`,
  },
  {
    pattern: /^(.+),\s*Earned premium million irr$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${p}، حق بیمه عایدشده (میلیون ریال)`
        : `${p}, earned premium (million rials)`,
  },
  {
    pattern: /^(.+),\s*Incurred loss million irr$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${p}، خسارت واقع‌شده (میلیون ریال)`
        : `${p}, incurred loss (million rials)`,
  },
  {
    pattern: /^(.+),\s*Cpi index 1395 100$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${cpiFa(p)}، شاخص قیمت مصرف‌کننده (۱۳۹۵=۱۰۰)`
        : `${p}, consumer price index (1395=100)`,
  },
  {
    pattern: /^(.+),\s*current prices$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${p}، ارزش افزوده به قیمت جاری (میلیارد ریال)`
        : `${p}, value added at current prices (billion rials)`,
  },
  {
    pattern: /^(.+),\s*constant 1390 prices$/i,
    label: (p, locale) =>
      locale === "fa"
        ? `${p}، ارزش افزوده به قیمت ثابت ۱۳۹۰ (میلیارد ریال)`
        : `${p}, value added at constant 1390 prices (billion rials)`,
  },
  {
    pattern: /^(.+),\s*poverty rate$/i,
    label: (p, locale) =>
      locale === "fa" ? `${regionFa(p)}، نرخ فقر (درصد)` : `${p}, poverty rate (percent)`,
  },
];

const CPI_FA: Record<string, string> = {
  "general index": "شاخص کل",
  "food and beverages": "خوراکی و آشامیدنی",
  "tobacco": "دخانیات",
  "clothing and footwear": "پوشاک و کفش",
  "housing, water, electricity, gas and other fuels": "مسکن، آب، برق، گاز و سایر سوخت‌ها",
  "furnishings, household equipment and routine household maintenance": "مبلمان و لوازم خانگی",
  "household furnishings and appliances and their repair and maintenance": "مبلمان، لوازم خانگی و تعمیر آن‌ها",
  "health": "بهداشت و درمان",
  "transport": "حمل‌ونقل",
  "communication": "ارتباطات",
  "recreation and culture": "تفریح و فرهنگ",
  "education": "آموزش",
  "restaurants and hotels": "رستوران و هتل",
  "miscellaneous goods and services": "کالاها و خدمات متفرقه",
};

function cpiFa(name: string): string {
  return CPI_FA[name.trim().toLowerCase()] ?? name.trim();
}

const REGION_FA: Record<string, string> = {
  central: "مرکز",
  "tehran metro": "کلان‌شهر تهران",
  northwest: "شمال غرب",
  zagros: "زاگرس",
  caspian: "خزر",
  "persian gulf": "خلیج فارس",
  northeast: "شمال شرق",
  southeast: "جنوب شرق",
};

function regionFa(name: string): string {
  return REGION_FA[name.trim().toLowerCase()] ?? name.trim();
}

export function sliceLabel(raw: string, locale: "en" | "fa"): string | null {
  for (const rule of PREFIXES) {
    const match = raw.match(rule.pattern);
    if (!match) continue;
    return rule.label(match[1].trim(), locale);
  }
  return null;
}
