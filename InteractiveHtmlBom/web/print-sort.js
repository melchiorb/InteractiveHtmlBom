/* Printable BOM sort helpers. */

var printValueParser = {
  prefixes: {
    giga: ["G", "g", "giga", "Giga", "GIGA"],
    mega: ["M", "mega", "Mega", "MEGA", "meg", "Meg", "MEG"],
    kilo: ["K", "k", "kilo", "Kilo", "KILO"],
    milli: ["m", "milli", "Milli", "MILLI"],
    micro: ["U", "u", "micro", "Micro", "MICRO", "\u03bc", "\u00b5"],
    nano: ["N", "n", "nano", "Nano", "NANO"],
    pico: ["P", "p", "pico", "Pico", "PICO"],
  },
  unitsShort: ["R", "r", "\u03a9", "\u03c9", "F", "f", "H", "h"],
  unitsLong: [
    "OHM", "Ohm", "ohm", "ohms",
    "FARAD", "Farad", "farad",
    "HENRY", "Henry", "henry",
  ],
  valueRegex: null,
  valueAltRegex: null,
}

function initPrintValueParser() {
  if (printValueParser.valueRegex) {
    return
  }
  var allPrefixes = printValueParser.prefixes.giga
    .concat(printValueParser.prefixes.mega)
    .concat(printValueParser.prefixes.kilo)
    .concat(printValueParser.prefixes.milli)
    .concat(printValueParser.prefixes.micro)
    .concat(printValueParser.prefixes.nano)
    .concat(printValueParser.prefixes.pico)
  var allUnits = printValueParser.unitsShort.concat(printValueParser.unitsLong)
  printValueParser.valueRegex = new RegExp(
    "^([0-9\\.]+)" +
    "\\s*(" + allPrefixes.join("|") + ")?" +
    "(" + allUnits.join("|") + ")?" +
    "(\\b.*)?$",
    "",
  )
  printValueParser.valueAltRegex = new RegExp(
    "^([0-9]*)" +
    "(" + printValueParser.unitsShort.join("|") + ")?" +
    "([GgMmKkUuNnPp])?" +
    "([0-9]*)" +
    "(\\b.*)?$",
    "",
  )
}

function getPrintValueMultiplier(prefix) {
  if (printValueParser.prefixes.giga.includes(prefix)) return 1e9
  if (printValueParser.prefixes.mega.includes(prefix)) return 1e6
  if (printValueParser.prefixes.kilo.includes(prefix)) return 1e3
  if (printValueParser.prefixes.milli.includes(prefix)) return 1e-3
  if (printValueParser.prefixes.micro.includes(prefix)) return 1e-6
  if (printValueParser.prefixes.nano.includes(prefix)) return 1e-9
  if (printValueParser.prefixes.pico.includes(prefix)) return 1e-12
  return 1
}

function inferPrintValueUnit(unit, ref) {
  if (unit) {
    unit = unit.toLowerCase()
    if (
      unit == "\u03a9" ||
      unit == "\u03c9" ||
      unit == "ohm" ||
      unit == "ohms"
    ) {
      return "r"
    }
    return unit[0]
  }

  var match = /^([a-z]+)\d+$/i.exec(ref || "")
  switch (Array.isArray(match) && match[1].toLowerCase()) {
    case "c": return "f"
    case "l": return "h"
    case "r":
    case "rv": return "r"
  }
  return null
}

function parsePrintValue(value, ref) {
  if (value === null || value === undefined) {
    return null
  }
  initPrintValueParser()
  var val = String(value).replace(/,/g, "").trim()
  var match = printValueParser.valueRegex.exec(val)
  if (Array.isArray(match)) {
    var unit = inferPrintValueUnit(match[3], ref)
    var val_i = parseFloat(match[1])
    if (!unit || isNaN(val_i)) return null
    if (match[2]) {
      val_i *= getPrintValueMultiplier(match[2])
    }
    return {
      val: val_i,
      unit: unit,
      extra: match[4] || "",
    }
  }

  match = printValueParser.valueAltRegex.exec(val)
  if (Array.isArray(match) && (match[1] || match[4])) {
    var unit = inferPrintValueUnit(match[2], ref)
    var intPart = match[1] || "0"
    var fracPart = match[4] || ""
    var val_i = parseFloat(intPart + "." + fracPart)
    if (!unit || isNaN(val_i)) return null
    if (match[3]) {
      val_i *= getPrintValueMultiplier(match[3])
    }
    return {
      val: val_i,
      unit: unit,
      extra: match[5] || "",
    }
  }
  return null
}

function printStringCompare(a, b) {
  a = String(a || "").toLowerCase()
  b = String(b || "").toLowerCase()
  if (a == b) return 0
  return a > b ? 1 : -1
}

function printNaturalStringCompare(a, b) {
  return String(a || "").localeCompare(
    String(b || ""),
    undefined,
    { numeric: true, sensitivity: "base" },
  )
}

function printFieldIndexForName(fieldName) {
  return config.fields.findIndex(
    (field) => field.toLowerCase() == fieldName.toLowerCase(),
  )
}

function firstPrintFieldValue(entry, fieldName) {
  var fieldIndex = printFieldIndexForName(fieldName)
  if (fieldIndex == -1 || entry.length == 0) {
    return ""
  }
  return pcbdata.bom.fields[entry[0][1]][fieldIndex]
}

function uniquePrintFieldValues(entry, fieldName) {
  var fieldIndex = printFieldIndexForName(fieldName)
  var values = []
  var seen = new Set()
  if (fieldIndex == -1) {
    return values
  }
  for (var ref of entry) {
    var value = pcbdata.bom.fields[ref[1]][fieldIndex]
    var key = String(value)
    if (!seen.has(key)) {
      seen.add(key)
      values.push(value === null || value === undefined ? "" : String(value))
    }
  }
  return values
}

function printEntryReferences(entry) {
  return entry.map((ref) => ref[0])
}

function printReferencePrefix(ref) {
  var match = /^[^0-9]*/.exec(ref || "")
  return match ? match[0] : ""
}

function printEntryReferencePrefix(entry) {
  return entry.length ? printReferencePrefix(entry[0][0]) : ""
}

function printComponentTypeRank(prefix) {
  var sortOrder = Array.isArray(config.component_sort_order)
    ? config.component_sort_order
    : []
  var fallbackRank = sortOrder.includes("~")
    ? sortOrder.indexOf("~")
    : sortOrder.length
  var rank = sortOrder.indexOf(prefix)
  return rank == -1 ? fallbackRank : rank
}

function comparePrintEntryTypes(a, b) {
  var prefixA = printEntryReferencePrefix(a)
  var prefixB = printEntryReferencePrefix(b)
  var rankA = printComponentTypeRank(prefixA)
  var rankB = printComponentTypeRank(prefixB)
  if (rankA != rankB) return rankA - rankB
  return printStringCompare(prefixA, prefixB)
}

function comparePrintEntryValues(a, b) {
  var valueA = firstPrintFieldValue(a, "Value")
  var valueB = firstPrintFieldValue(b, "Value")
  var parsedA = parsePrintValue(valueA, a.length ? a[0][0] : "")
  var parsedB = parsePrintValue(valueB, b.length ? b[0][0] : "")
  if (parsedA === null && parsedB === null) {
    return printStringCompare(valueA, valueB)
  }
  if (parsedA === null) return 1
  if (parsedB === null) return -1
  if (parsedA.unit != parsedB.unit) {
    return printStringCompare(parsedA.unit, parsedB.unit)
  }
  if (parsedA.val != parsedB.val) {
    return parsedA.val > parsedB.val ? 1 : -1
  }
  return printStringCompare(parsedA.extra, parsedB.extra)
}

function comparePrintEntryFootprints(a, b) {
  return printStringCompare(
    uniquePrintFieldValues(a, "Footprint").join(", "),
    uniquePrintFieldValues(b, "Footprint").join(", "),
  )
}

function comparePrintEntryReferences(a, b) {
  return printNaturalStringCompare(
    printEntryReferences(a).join(", "),
    printEntryReferences(b).join(", "),
  )
}

function comparePrintableEntries(a, b) {
  return (
    comparePrintEntryTypes(a, b) ||
    comparePrintEntryValues(a, b) ||
    comparePrintEntryFootprints(a, b) ||
    b.length - a.length ||
    comparePrintEntryReferences(a, b)
  )
}

function sortPrintableBomEntries(entries) {
  return entries.sort(comparePrintableEntries)
}
