import assert from "node:assert/strict";
import test from "node:test";

import { cropYear, closeOfPeriod } from "./period.ts";
import { deflate, moneyKind } from "../data/deflate.ts";
import { pickPrimaryCode } from "./modality.ts";
import { sliceLabel } from "./slice-labels.ts";

test("crop year 2010/11 is 2010, not November", () => {
  assert.equal(cropYear("2010/11"), 2010);
  assert.equal(cropYear("2026/27"), 2026);
  assert.equal(cropYear("2011/11/26"), null);
});

test("CPI deflator rebases to the base year", () => {
  const index = { "2015": 100, "2020": 200 };
  assert.equal(deflate(200, 2020, index, 2015), 100);
  assert.equal(deflate(50, 2014, index, 2015), null);
});

test("production pages open on production and gold on the close", () => {
  const apples = [
    { code: "qcl:Area harvested", label: "Area harvested", unit: "ha" },
    { code: "qcl:Yield", label: "Yield", unit: "kg/ha" },
    { code: "qcl:Production", label: "Production", unit: "t" },
  ];
  assert.equal(pickPrimaryCode(apples, "Apples, Production"), "qcl:Production");
  const gold = [
    { code: "coin_open", label: "Emami open", unit: "rial" },
    { code: "coin_close", label: "Emami close", unit: "rial" },
  ];
  assert.equal(pickPrimaryCode(gold, "Emami gold coin"), "coin_close");
});

test("a dollar amount and a rial amount are deflatable; an exchange rate is not", () => {
  assert.equal(moneyKind("current US$", "GDP (current US$)", "NY.GDP.MKTP.CD"), "usd_nominal");
  assert.equal(moneyKind("billion rials", "Money supply", "m2"), "lcu_nominal");
  assert.equal(moneyKind("rials per US$", "Parallel rate", "parallel"), null);
});

test("a province breakdown names the place, the measure and the unit", () => {
  assert.equal(
    sliceLabel("Gdp per capita excl oil thousand rial, گیلان", "fa"),
    "گیلان، تولید ناخالص داخلی سرانه بدون نفت (هزار ریال)"
  );
  assert.equal(
    sliceLabel("Average household size, Tehran", "en"),
    "Tehran, average household size (persons)"
  );
});

test("monthly close keeps the last point in the month", () => {
  const times = [Date.UTC(2020, 0, 2), Date.UTC(2020, 0, 20), Date.UTC(2020, 1, 3)];
  const out = closeOfPeriod(times, [1, 9, 4], "monthly");
  assert.deepEqual(out.values, [9, 4]);
});
