/** A dataset string names this publisher. Short keys match a token, not a substring. */
const RULES: [RegExp, string, string][] = [
  [/tgju/, "Tehran gold and currency exchange", "شبکه اطلاع‌رسانی طلا و ارز"],
  [/navasan/, "Navasan", "نوسان"],
  [/bahmani/, "Bahmani-Oskooee", "بهمنی اسکوئی"],
  [/(^|[^a-z])imf([^a-z]|$)/, "International Monetary Fund", "صندوق بین‌المللی پول"],
  [/(^|[^a-z])ifs([^a-z]|$)/, "International Monetary Fund", "صندوق بین‌المللی پول"],
  [/weo/, "International Monetary Fund", "صندوق بین‌المللی پول"],
  [/wdi|worldbank|world[- ]bank|(^|[^a-z])wb\d/, "World Bank", "بانک جهانی"],
  [/gfdd/, "World Bank", "بانک جهانی"],
  [/(^|[^a-z])fao/, "Food and Agriculture Organization", "سازمان خواربار و کشاورزی"],
  [/wid\.world|(^|[^a-z])wid([^a-z]|$)/, "World Inequality Database", "پایگاه نابرابری جهان"],
  [/owid/, "Our World in Data", "دنیای ما در داده"],
  [/(^|[^a-z])cbi([^a-z]|$)/, "Central Bank of Iran", "بانک مرکزی ایران"],
  [/(^|[^a-z])sci([^a-z]|$)|(^|[^a-z])amar([^a-z]|$)/, "Statistical Centre of Iran", "مرکز آمار ایران"],
  [/opec/, "OPEC", "اوپک"],
  [/usgs/, "US Geological Survey", "سازمان زمین‌شناسی آمریکا"],
  [/pahlavi/, "Pahlavi-era statistics", "آمار دوره پهلوی"],
  [/(^|[^a-z])cia([^a-z]|$)/, "US Central Intelligence Agency", "سازمان اطلاعات مرکزی آمریکا"],
  [/bimeh/, "Central Insurance of Iran", "بیمه مرکزی ایران"],
  [/frus/, "Foreign Relations of the United States", "مجموعه روابط خارجی ایالات متحده"],
  [/unctad/, "UN Trade and Development", "کنفرانس تجارت و توسعه ملل متحد"],
  [/imidro/, "IMIDRO", "ایمیدرو"],
  [/gastat/, "Saudi General Authority for Statistics", "اداره کل آمار عربستان"],
  [/bcra/, "Central Bank of Argentina", "بانک مرکزی آرژانتین"],
  [/banco-espana|banco de espa/, "Bank of Spain", "بانک اسپانیا"],
  [/ussr|narodnoe/, "Soviet and Russian statistical yearbooks", "سالنامه‌های آماری شوروی و روسیه"],
  [/(^|[^a-z])mimt([^a-z]|$)/, "Ministry of Industry, Mine and Trade", "وزارت صنعت، معدن و تجارت"],
  [/iran-data-portal/, "Iran Data Portal", "درگاه داده‌های ایران"],
  [/iranica|encyclopaedia iranica/, "Encyclopaedia Iranica", "دانشنامه ایرانیکا"],
  [/unesco/, "UNESCO", "یونسکو"],
  [/(^|[^a-z])wto([^a-z]|$)/, "World Trade Organization", "سازمان تجارت جهانی"],
  [/(^|[^a-z])eia([^a-z]|$)/, "US Energy Information Administration", "اداره اطلاعات انرژی آمریکا"],
  [/(^|[^a-z])fred([^a-z]|$)/, "FRED", "FRED"],
  [/ustr/, "Office of the US Trade Representative", "نماینده تجاری ایالات متحده"],
  [/oica/, "International Organization of Motor Vehicle Manufacturers", "سازمان بین‌المللی سازندگان خودرو"],
  [/usaid/, "USAID", "آژانس توسعه بین‌المللی آمریکا"],
  [/usbm|bureau of mines/, "US Bureau of Mines", "اداره معادن آمریکا"],
  [/majlis/, "Majlis", "مجلس"],
  [/plan-budget|plan and budget/, "Plan and Budget Organization", "سازمان برنامه و بودجه"],
  [/ports-maritime|ports and maritime/, "Ports and Maritime Organization", "سازمان بنادر و دریانوردی"],
  [/iccima/, "Iran Chamber of Commerce", "اتاق بازرگانی ایران"],
  [/stimson/, "Stimson Center", "مرکز استیمسون"],
  [/tehran times/, "Tehran Times", "تهران تایمز"],
  [/presstv/, "PressTV", "پرس‌تی‌وی"],
  [/wikipedia/, "Wikipedia", "ویکی‌پدیا"], // only when the string is prose; see pageSources
  [/(^|[^a-z])rusi([^a-z]|$)/, "RUSI", "RUSI"],
  [/merip/, "MERIP", "MERIP"],
  [/(^|[^a-z])agsi([^a-z]|$)/, "Arab Gulf States Institute", "Arab Gulf States Institute"],
  [/oil & gas journal|oil and gas journal/, "Oil & Gas Journal", "نشریه نفت و گاز"],
  [/esfahani/, "Esfahani and Pesaran", "اصفهانی و پسران"],
  [/farzanegan/, "Farzanegan and Gholipour", "فرزانگان و قلی‌پور"],
  [/eumofa/, "European Market Observatory for Fisheries and Aquaculture", "رصدخانه بازار شیلات اتحادیه اروپا"],
  [/cadivi|cencoex|dicom/, "Venezuelan official exchange regimes", "نهادهای رسمی ارزی ونزوئلا"],
];

function citationHead(raw: string): string {
  const head = raw.split(/\s[-–—]\s/)[0].replace(/\([^)]*\)/g, " ").replace(/\s+/g, " ").trim();
  if (head.length < 4 || head.length > 80) return "";
  if (/[a-z]{2,}__[a-z0-9]/i.test(head)) return "";
  if (!/\s/.test(head) && !/^[A-Z]{2,8}$/.test(head)) return "";
  if (!/[A-Za-z]{3}/.test(head)) return "";
  return head;
}

/** Publishers actually present on a chart, in words. Computed columns are not publishers. */
export function pageSources(datasets: string[], fa: boolean): string {
  const names: string[] = [];
  const add = (name: string) => {
    if (name && !names.includes(name)) names.push(name);
  };
  for (const raw of datasets) {
    const low = (raw || "").toLowerCase();
    if (!low || low.includes("computed")) continue;
    let matched = false;
    for (const [pattern, en, faName] of RULES) {
      // A dataset id such as bahmani_oskooee_tgju_wikipedia is not a Wikipedia citation.
      if (pattern.source === "wikipedia" && !/\s/.test(raw)) continue;
      if (pattern.test(low)) {
        add(fa ? faName : en);
        matched = true;
      }
    }
    if (!matched) add(citationHead(raw));
  }
  return names.join(fa ? "، " : ", ");
}

const INDICATOR_CODE = /\b[A-Z]{1,8}(?:[._][A-Z0-9]{2,})+\b/g;

/** Publishers named in the chart's citations, not inferred from a dataset tag. */
export function citationPublishers(orgs: string[], fa: boolean): string {
  return pageSources(
    (orgs || []).filter((org) => org && !/bookkeeping|compiled by this project/i.test(org)),
    fa
  );
}

/** Visible citation. Indicator codes stay out. Persian pages get the Persian publisher name. */
export function citationText(org: string, fa: boolean): string {
  if (/compiled by this project|bookkeeping/i.test(org || "")) {
    return fa ? "گردآوری از منابع ثانویه" : "Compiled from secondary sources";
  }
  if (fa) {
    const named = pageSources([org], true);
    if (named) return named;
  }
  let text = (org || "")
    .replace(INDICATOR_CODE, "")
    .replace(/\(\s*,?\s*\)/g, "")
    .replace(/,\s*,/g, ",")
    .replace(/\(\s*,/g, "(")
    .replace(/,\s*\)/g, ")")
    .replace(/\s{2,}/g, " ")
    .replace(/\s+,/g, ",")
    .trim()
    .replace(/^[,.\s]+|[,.\s]+$/g, "");
  return text || (fa ? "منبع منتشرشده" : "Published source");
}

/** Publisher name for the directory filter, from the chart's primary source. */
export function sourceWords(raw: string, fa: boolean): string {
  const named = pageSources([raw], fa);
  if (named) return named;
  const words = raw.replace(/[._]+/g, " ").replace(/-/g, " ").replace(/\s+/g, " ").trim();
  if (/[a-z]{2,}__[a-z0-9_]/i.test(raw)) return fa ? "منبع منتشرشده" : "Published source";
  return words || (fa ? "منبع منتشرشده" : "Published source");
}
