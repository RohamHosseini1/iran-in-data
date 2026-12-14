#!/usr/bin/env python3
"""Persian titles for the pages split off in this branch.

Style matches the existing titles: a short noun phrase, a Persian comma,
the unit in parentheses when the English title carries one.
"""
from __future__ import annotations

import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TITLES = {
    "pahlavi__exports_by_commodity_value_1956_59__animal_casings_export_value": "صادرات روده، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__carpets_export_value": "صادرات فرش، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__cumin_seeds_export_value": "صادرات زیره، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__fruits_export_value": "صادرات میوه، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__gums_export_value": "صادرات صمغ، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__hair_export_value": "صادرات مو، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__hides_and_skins_export_value": "صادرات پوست و چرم خام، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__minerals_export_value": "صادرات مواد معدنی، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__oilseeds_export_value": "صادرات دانه‌های روغنی، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__other_export_value": "صادرات سایر کالاها، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__raw_cotton_export_value": "صادرات پنبه خام، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__rice_export_value": "صادرات برنج، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__timber_export_value": "صادرات چوب، ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__total_export_value": "صادرات کالا، جمع ارزش به دلار آمریکا",
    "pahlavi__exports_by_commodity_value_1956_59__wool_export_value": "صادرات پشم، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__automotive_and_spare_parts_import_value": "واردات خودرو و قطعات، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__chemicals_and_drugs_import_value": "واردات مواد شیمیایی و دارو، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__cotton_textiles_import_value": "واردات منسوجات پنبه‌ای، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__dyes_import_value": "واردات رنگ، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__edible_oils_and_fats_import_value": "واردات روغن و چربی خوراکی، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__glassware_import_value": "واردات شیشه، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__hats_umbrellas_and_shoes_import_value": "واردات کلاه، چتر و کفش، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__iron_and_steel_import_value": "واردات آهن و فولاد، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__leather_goods_import_value": "واردات چرم، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__lubricants_import_value": "واردات روغن صنعتی، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__machinery_import_value": "واردات ماشین‌آلات، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__other_import_value": "واردات سایر کالاها، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__paper_products_import_value": "واردات کاغذ، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__radios_import_value": "واردات رادیو، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__silk_textiles_import_value": "واردات منسوجات ابریشمی، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__sugar_import_value": "واردات شکر، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__tea_import_value": "واردات چای، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__tires_and_tubes_import_value": "واردات تایر و تیوب، ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__total_import_value": "واردات کالا، جمع ارزش به دلار آمریکا",
    "pahlavi__imports_by_commodity_value_1956_59__woolen_textiles_import_value": "واردات منسوجات پشمی، ارزش به دلار آمریکا",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__consumption_total_total_fat_equivalent_tons": "مصرف کل لبنیات، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__high_value_consumption_cream_fat_equivalent_tons": "مصرف خامه، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__high_value_consumption_powdered_milk_fat_equivalent_tons": "مصرف شیر خشک، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__high_value_consumption_yogurt_urban_fat_equivalent_tons": "مصرف ماست شهری، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__low_value_consumption_butter_fat_equivalent_tons": "مصرف کره، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__low_value_consumption_butter_oil_fat_equivalent_tons": "مصرف روغن کره، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__low_value_consumption_cheese_fat_equivalent_tons": "مصرف پنیر، معادل چربی",
    "pahlavi_hh__dairy_consumption_by_type_1972_1977__low_value_consumption_yogurt_rural_fat_equivalent_tons": "مصرف ماست روستایی، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__high_cost_milk_supply_cross_bred_cows_fat_equivalent_tons": "عرضه شیر گاو دورگه، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__low_cost_milk_supply_buffaloes_fat_equivalent_tons": "عرضه شیر گاومیش، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__low_cost_milk_supply_goats_fat_equivalent_tons": "عرضه شیر بز، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__low_cost_milk_supply_local_cows_fat_equivalent_tons": "عرضه شیر گاو بومی، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__low_cost_milk_supply_sheep_fat_equivalent_tons": "عرضه شیر گوسفند، معادل چربی",
    "pahlavi_hh__milk_supply_by_source_1972_1977__supply_total_total_head_000_fat_equivalent_tons": "عرضه کل شیر، معادل چربی",
    "pahlavi_hh__nonfood_consumption_index_1955_1958__cement": "شاخص مصرف سیمان",
    "pahlavi_hh__nonfood_consumption_index_1955_1958__electricity": "شاخص مصرف برق",
    "pahlavi_hh__nonfood_consumption_index_1955_1958__kerosene": "شاخص مصرف نفت سفید",
    "pahlavi_hh__nonfood_consumption_index_1955_1958__textiles": "شاخص مصرف منسوجات",
    "pahlavi_hh__nonfood_consumption_index_1955_1958__tobacco": "شاخص مصرف تنباکو",
    "wdi__EN.URB.MCTY": "جمعیت شهرهای بالای یک میلیون نفر",
    "wdi__FR.INR.DPST": "نرخ بهره سپرده (درصد)",
    "wdi__FR.INR.LEND": "نرخ بهره وام (درصد)",
    "wdi__FR.INR.LNDP": "شکاف نرخ بهره وام و سپرده (درصد)",
    "wdi__GD_WBL_OVL_ENF": "شاخص ادراک اجرا، زنان و کسب‌وکار و قانون",
    "wdi__GD_WBL_OVL_SFR": "شاخص چارچوب حمایتی، زنان و کسب‌وکار و قانون",
    "wdi__GOV_WGI_CC_EST": "مهار فساد، برآورد حکمرانی",
    "wdi__GOV_WGI_GE_EST": "کارآمدی دولت، برآورد حکمرانی",
    "wdi__GOV_WGI_PV_EST": "ثبات سیاسی، برآورد حکمرانی",
    "wdi__GOV_WGI_RL_EST": "حاکمیت قانون، برآورد حکمرانی",
    "wdi__GOV_WGI_RQ_EST": "کیفیت مقررات، برآورد حکمرانی",
    "wdi__GOV_WGI_VA_EST": "حق اظهارنظر و پاسخگویی، برآورد حکمرانی",
    "wdi__HD_HCIP_EDUC_FE": "شاخص سرمایه انسانی، رکن آموزش، زنان",
    "wdi__HD_HCIP_EDUC_TO": "شاخص سرمایه انسانی، رکن آموزش",
    "wdi__HD_HCIP_HLTH_FE": "شاخص سرمایه انسانی، رکن سلامت، زنان",
    "wdi__HD_HCIP_HLTH_TO": "شاخص سرمایه انسانی، رکن سلامت",
    "wdi__HD_HCIP_OTJL_FE": "شاخص سرمایه انسانی، یادگیری حین کار، زنان",
    "wdi__HD_HCIP_OTJL_TO": "شاخص سرمایه انسانی، یادگیری حین کار",
    "wdi__HD_HCIP_OVRL_MA": "شاخص سرمایه انسانی، مردان",
    "wdi__HD_HCIP_OVRL_TO": "شاخص سرمایه انسانی",
    "wdi__IS.AIR.DPRT": "حمل‌ونقل هوایی، پروازهای ثبت‌شده",
    "wdi__PA.NUS.FCRF": "نرخ رسمی ارز (واحد پول ملی به ازای دلار)",
    "wdi__PA.NUS.PPP": "ضریب برابری قدرت خرید، تولید ناخالص داخلی",
    "wdi__PA.NUS.PRVT.PP": "ضریب برابری قدرت خرید، مصرف خانوار",
    "wdi__SE.PRM.AGES": "سن آغاز دبستان (سال)",
    "wdi__SE.PRM.DURS": "آموزش ابتدایی، طول دوره (سال)",
    "wdi__SE.PRM.TCHR": "آموزش ابتدایی، آموزگاران",
    "wdi__SE.SEC.AGES": "سن آغاز دوره اول متوسطه (سال)",
    "wdi__SE.SEC.DURS": "آموزش متوسطه، طول دوره (سال)",
    "wdi__SE.SEC.ENRL.VO": "آموزش متوسطه، دانش‌آموزان فنی و حرفه‌ای",
    "wdi__SH.IMM.IDPT": "واکسیناسیون، سه‌گانه (درصد کودکان ۱۲ تا ۲۳ ماهه)",
    "wdi__SH.IMM.MEAS": "واکسیناسیون، سرخک (درصد کودکان ۱۲ تا ۲۳ ماهه)",
    "wdi__SH_UHC_FH40_FURTHER": "جمعیتی که هزینه درمان آن‌ها را فقیرتر می‌کند (درصد)",
    "wdi__SH_UHC_FH40_IMPOV": "جمعیتی که هزینه درمان آن‌ها را به زیر خط فقر می‌برد (درصد)",
    "wdi__SH_UHC_FH40_PUSHED": "جمعیتی که هزینه درمان آن‌ها را به فقر می‌راند (درصد)",
    "wdi__SH_UHC_SCI_CAPACITY": "پوشش خدمات سلامت همگانی، ظرفیت و دسترسی",
    "wdi__SH_UHC_SCI_NCD": "پوشش خدمات سلامت همگانی، بیماری‌های غیرواگیر",
    "wdi__SH_UHC_SCI_RMNCH": "پوشش خدمات سلامت همگانی، سلامت مادر و کودک",
    "wdi__SI.DST.FRST.20": "سهم درآمدی ۲۰ درصد پایین",
    "wdi__SI.POV.DDAY": "نرخ فقر، ۳ دلار در روز (۲۰۲۱، برابری قدرت خرید)",
    "wdi__SI.POV.GAPS": "شکاف فقر، ۳ دلار در روز (۲۰۲۱، برابری قدرت خرید)",
    "wdi__SI.POV.MPWB": "فقر چندبعدی، نسبت جمعیت",
    "wdi__SI.POV.SOPO": "نرخ فقر در خط فقر اجتماعی",
    "wdi__SM.POP.ASYS.EO": "پناهجویان بر اساس کشور مبدأ",
    "wdi__SM.POP.FDIP": "آوارگان اجباری",
    "wdi__SM.POP.RHCR.EO": "پناهندگان کمیساریای پناهندگان، بر اساس کشور مبدأ",
    "wdi__SP.POP.GROW": "رشد جمعیت (درصد سالانه)",
    "wdi__SP.URB.GROW": "رشد جمعیت شهری (درصد سالانه)",
    "wdi__ST.INT.DPRT": "گردشگری بین‌المللی، تعداد خروجی‌ها",
}


def main():
    missing = []
    charts = os.path.join(ROOT, "data", "charts")
    for cid, title in TITLES.items():
        path = os.path.join(charts, cid.replace("/", "_"), "meta.json")
        if not os.path.isfile(path):
            missing.append(cid)
            continue
        meta = json.load(open(path, encoding="utf-8"))
        meta["title_fa"] = title
        with open(path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
            f.write("\n")
    reg_path = os.path.join(ROOT, "data", "processed", "CHART_REGISTRY.csv")
    with open(reg_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    seen = set()
    for row in rows:
        title = TITLES.get(row["chart_id"])
        if title:
            row["title_fa"] = title
            seen.add(row["chart_id"])
    with open(reg_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"titled {len(TITLES) - len(missing)} missing {missing} registry {len(seen)}")


if __name__ == "__main__":
    main()
