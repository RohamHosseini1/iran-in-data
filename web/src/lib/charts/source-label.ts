/** Publisher name for the series-details line and the directory filter. */
export function sourceWords(raw: string, fa: boolean): string {
  const low = (raw || "").toLowerCase();
  const table: [string, string, string][] = [
    ["faostat", "Food and Agriculture Organization", "سازمان خواربار و کشاورزی"],
    ["wdi", "World Bank, World Development Indicators", "بانک جهانی، شاخص‌های توسعه جهان"],
    ["world bank", "World Bank", "بانک جهانی"],
    ["weo", "International Monetary Fund, World Economic Outlook", "صندوق بین‌المللی پول، چشم‌انداز اقتصاد جهان"],
    ["imf", "International Monetary Fund", "صندوق بین‌المللی پول"],
    ["wid", "World Inequality Database", "پایگاه نابرابری جهان"],
    ["owid", "Our World in Data", "دنیای ما در داده"],
    ["tgju", "Tehran gold and currency exchange", "شبکه اطلاع‌رسانی طلا و ارز"],
    ["pahlavi", "Pahlavi-era statistics", "آمار دوره پهلوی"],
    ["cbi", "Central Bank of Iran", "بانک مرکزی ایران"],
    ["sci", "Statistical Centre of Iran", "مرکز آمار ایران"],
    ["usgs", "US Geological Survey", "سازمان زمین‌شناسی آمریکا"],
    ["cia", "US Central Intelligence Agency", "سازمان اطلاعات مرکزی آمریکا"],
    ["opec", "OPEC", "اوپک"],
    ["unctad", "UN Trade and Development", "کنفرانس تجارت و توسعه ملل متحد"],
    ["frus", "US Foreign Relations series", "مجموعه روابط خارجی آمریکا"],
    ["bimeh", "Central Insurance of Iran", "بیمه مرکزی ایران"],
  ];
  for (const [key, en, faName] of table) {
    if (low.startsWith(key) || low.includes(key)) return fa ? faName : en;
  }
  const words = raw.replace(/[._]+/g, " ").replace(/-/g, " ").replace(/\s+/g, " ").trim();
  if (/[a-z]{2,}__[a-z0-9_]/i.test(raw)) return fa ? "منبع منتشرشده" : "Published source";
  return words || (fa ? "منبع منتشرشده" : "Published source");
}
