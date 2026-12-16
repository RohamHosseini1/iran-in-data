/** Publishers actually present on a chart, in words. Computed columns are not publishers. */
export function pageSources(datasets: string[], fa: boolean): string {
  const names: string[] = [];
  const add = (name: string) => {
    if (name && !names.includes(name)) names.push(name);
  };
  for (const raw of datasets) {
    const low = (raw || "").toLowerCase();
    if (!low || low.includes("computed")) continue;
    if (low.includes("tgju")) add(fa ? "شبکه اطلاع‌رسانی طلا و ارز" : "Tehran gold and currency exchange");
    if (low.includes("navasan")) add(fa ? "نوسان" : "Navasan");
    if (low.includes("bahmani")) add(fa ? "بهمنی اسکوئی" : "Bahmani-Oskooee");
    if (low.includes("imf") || low.includes("ifs")) add(fa ? "صندوق بین‌المللی پول" : "International Monetary Fund");
    if (low.includes("wdi") || low.includes("worldbank") || low.includes("world bank"))
      add(fa ? "بانک جهانی" : "World Bank");
    if (low.includes("faostat") || low.includes("fao")) add(fa ? "سازمان خواربار و کشاورزی" : "Food and Agriculture Organization");
    if (low.includes("weo")) add(fa ? "صندوق بین‌المللی پول" : "International Monetary Fund");
    if (low.includes("wid")) add(fa ? "پایگاه نابرابری جهان" : "World Inequality Database");
    if (low.includes("owid")) add(fa ? "دنیای ما در داده" : "Our World in Data");
    if (low.includes("cbi")) add(fa ? "بانک مرکزی ایران" : "Central Bank of Iran");
    if (low.includes("sci") || low.includes("amar")) add(fa ? "مرکز آمار ایران" : "Statistical Centre of Iran");
    if (low.includes("opec")) add(fa ? "اوپک" : "OPEC");
    if (low.includes("usgs")) add(fa ? "سازمان زمین‌شناسی آمریکا" : "US Geological Survey");
    if (low.includes("pahlavi")) add(fa ? "آمار دوره پهلوی" : "Pahlavi-era statistics");
    if (low.includes("cia")) add(fa ? "سازمان اطلاعات مرکزی آمریکا" : "US Central Intelligence Agency");
  }
  return names.join(fa ? "، " : ", ");
}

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
