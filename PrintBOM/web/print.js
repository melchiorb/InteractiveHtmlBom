/* Printable assembly sheet generation. */

var markedFootprints = new Set()
var highlightedFootprints = []
var highlightedNet = null
var renderJobs = []
var activeLayerView = config.print_layer_view || "auto"
var activeOrientation = "auto"
var activeColorMode = "bw"
var printMediaActive = false
var autoEntriesNeedBothSides = false

if (!["auto", "F", "B", "FB"].includes(activeLayerView)) {
  activeLayerView = "auto"
}

var settings = {
  highlightpin1: config.highlight_pin1,
  boardRotation: config.board_rotation * 5,
  offsetBackRotation: config.offset_back_rotation,
  renderPads: true,
  renderReferences: true,
  renderValues: true,
  renderDnpOutline: false,
  renderTracks: "tracks" in pcbdata,
  renderZones: "zones" in pcbdata,
  netColors: {},
}

function getEffectiveOrientation() {
  if (activeOrientation != "auto") {
    return activeOrientation
  }
  if (
    activeLayerView == "FB" ||
    (activeLayerView == "auto" && autoEntriesNeedBothSides)
  ) {
    return "landscape"
  }
  return "portrait"
}

function updatePageSizeCss() {
  var orientation = getEffectiveOrientation()
  var style = document.getElementById("print-page-size-style")
  if (orientation == "landscape") {
    style.textContent =
      "@media print { @page { size: landscape; margin: 8mm; } }"
    document.documentElement.style.setProperty("--print-page-width", "281mm")
    document.documentElement.style.setProperty("--print-page-height", "180mm")
  } else {
    style.textContent =
      "@media print { @page { size: portrait; margin: 8mm; } }"
    document.documentElement.style.setProperty("--print-page-width", "194mm")
    document.documentElement.style.setProperty("--print-page-height", "250mm")
  }
}

function applyLayoutClasses() {
  var root = document.getElementById("topmostdiv")
  var orientation = getEffectiveOrientation()
  root.classList.toggle("orientation-portrait", orientation == "portrait")
  root.classList.toggle("orientation-landscape", orientation == "landscape")
  root.classList.toggle(
    "single-side",
    !(
      activeLayerView == "FB" ||
      (activeLayerView == "auto" && autoEntriesNeedBothSides)
    ),
  )
  root.classList.toggle("bw", activeColorMode == "bw")
}

function setPrintRendering(active) {
  printMediaActive = active
  document
    .getElementById("topmostdiv")
    .classList.toggle("print-rendering", active)
  updatePageSizeCss()
  applyLayoutClasses()
}

function scheduleRenderAllBoards() {
  window.requestAnimationFrame(function () {
    renderAllBoards()
  })
}

function isPrintRendering() {
  return (
    printMediaActive ||
    (window.matchMedia && window.matchMedia("print").matches)
  )
}

function getCanvasPixelRatio() {
  return isPrintRendering() ? 1 : window.devicePixelRatio || 1
}

function getPrintableBomList() {
  var bomTable = ["auto", "FB"].includes(activeLayerView)
    ? pcbdata.bom.both
    : pcbdata.bom[activeLayerView]
  var table = bomTable ? bomTable.slice() : []
  if (config.print_bom_mode == "ungrouped") {
    var expanded = []
    for (var row of table) {
      for (var ref of row) {
        expanded.push([ref])
      }
    }
    return sortPrintableBomEntries(expanded)
  }
  return sortPrintableBomEntries(table)
}

function uniqueValuesForField(entry, fieldIndex) {
  var values = []
  var seen = new Set()
  for (var ref of entry) {
    var value = pcbdata.bom.fields[ref[1]][fieldIndex]
    var key = String(value)
    if (!seen.has(key)) {
      seen.add(key)
      values.push(value)
    }
  }
  return values
}

function uniqueValuesForFieldName(entry, fieldName) {
  var fieldIndex = config.fields.findIndex(
    (field) => field.toLowerCase() == fieldName.toLowerCase(),
  )
  if (fieldIndex == -1) {
    return []
  }
  return uniqueValuesForField(entry, fieldIndex)
    .map(formatValue)
    .filter(Boolean)
}

function entryReferences(entry) {
  return entry.map((ref) => ref[0])
}

function entryLayerList(entry) {
  var layers = new Set()
  for (var ref of entry) {
    layers.add(pcbdata.footprints[ref[1]].layer)
  }
  var ordered = []
  if (layers.has("F")) {
    ordered.push("F")
  }
  if (layers.has("B")) {
    ordered.push("B")
  }
  return ordered.length ? ordered : ["F"]
}

function formatValue(value) {
  if (value === null || value === undefined) {
    return ""
  }
  return String(value)
}

function addDetailsRow(table, label, value) {
  var tr = document.createElement("tr")
  var th = document.createElement("th")
  var td = document.createElement("td")
  th.textContent = label
  td.textContent = formatValue(value)
  tr.appendChild(th)
  tr.appendChild(td)
  table.appendChild(tr)
}

function createDetailsTable(entry) {
  var table = document.createElement("table")
  table.className = "details-table"
  addDetailsRow(table, "References", entryReferences(entry).join(", "))
  addDetailsRow(table, "Quantity", entry.length)
  addDetailsRow(table, "Layer", entryLayers(entry))
  for (var i = 0; i < config.fields.length; i++) {
    addDetailsRow(
      table,
      config.fields[i],
      uniqueValuesForField(entry, i).map(formatValue).join(", "),
    )
  }
  return table
}

function layerLabel(layer) {
  return layer == "F" ? "Front" : "Back"
}

function layersToRender(entry) {
  if (activeLayerView == "F") {
    return ["F"]
  }
  if (activeLayerView == "B") {
    return ["B"]
  }
  if (activeLayerView == "auto") {
    return entryLayerList(entry)
  }
  return ["F", "B"]
}

function entryUsesBothSides(entry) {
  return layersToRender(entry).length > 1
}

function titleForEntry(entry) {
  var refs = entryReferences(entry).join(", ")
  var details = []
  var values = uniqueValuesForFieldName(entry, "Value").join(", ")
  if (values) {
    details.push(values)
  }

  return refs + " - " + details.join(" ") + " - " + entry.length + "x"
}

function subtitleForEntry(entry) {
  return uniqueValuesForFieldName(entry, "Footprint").join(", ")
}

function projectTitle() {
  return pcbdata.metadata.title || "Printable Assembly BOM"
}

function makeCanvasDict(layer, stack) {
  var names = ["bg", "fab", "silk", "highlight"]
  var canvasdict = {
    transform: {
      x: 0,
      y: 0,
      s: 1,
      panx: 0,
      pany: 0,
      zoom: 1,
    },
    layer: layer,
  }
  for (var name of names) {
    var canvas = document.createElement("canvas")
    canvas.className = "canvas-" + name
    canvasdict[name] = canvas
    stack.appendChild(canvas)
  }
  return canvasdict
}

function renderCanvasDict(canvasdict, stack, entry) {
  var rect = stack.getBoundingClientRect()
  var pixelRatio = getCanvasPixelRatio()
  var width = Math.max(1, Math.floor(rect.width * pixelRatio))
  var height = Math.max(1, Math.floor(rect.height * pixelRatio))
  highlightedFootprints = entry.map((ref) => ref[1])
  highlightedNet = null
  recalcLayerScale(canvasdict, width, height)
  for (var name of ["bg", "fab", "silk", "highlight"]) {
    canvasdict[name].style.width = rect.width + "px"
    canvasdict[name].style.height = rect.height + "px"
  }
  prepareLayer(canvasdict)
  drawPrintBackground(canvasdict, entry)
  drawPrintSelectedFootprints(canvasdict, entry)
  drawPrintCallouts(canvasdict, entry)
  if (isPrintRendering()) {
    flattenPrintCanvases(canvasdict)
  }
}

function flattenPrintCanvases(canvasdict) {
  var composite = document.createElement("canvas")
  composite.width = canvasdict.highlight.width
  composite.height = canvasdict.highlight.height
  var compositeCtx = composite.getContext("2d")
  for (var name of ["bg", "fab", "silk", "highlight"]) {
    compositeCtx.drawImage(canvasdict[name], 0, 0)
  }

  var target = canvasdict.highlight
  var targetCtx = target.getContext("2d")
  targetCtx.save()
  targetCtx.setTransform(1, 0, 0, 1, 0, 0)
  targetCtx.clearRect(0, 0, target.width, target.height)
  targetCtx.drawImage(composite, 0, 0)
  targetCtx.restore()

  for (var layer of ["bg", "fab", "silk"]) {
    clearCanvas(canvasdict[layer])
  }
}

function drawPrintBackground(canvasdict, entry) {
  clearCanvas(canvasdict.bg)
  clearCanvas(canvasdict.fab)
  clearCanvas(canvasdict.silk)
  drawEdgeCuts(
    canvasdict.bg,
    canvasdict.transform.s * canvasdict.transform.zoom,
  )
  drawPrintContextFootprints(canvasdict, entry)
}

function drawPrintContextFootprints(canvasdict, entry) {
  var selected = new Set(entry.map((ref) => ref[1]))
  var ctx = canvasdict.bg.getContext("2d")
  var scale = canvasdict.transform.s * canvasdict.transform.zoom
  var style = getComputedStyle(topmostdiv)
  var contextColor =
    style.getPropertyValue("--fabrication-text-color") || "#777"
  ctx.save()
  ctx.strokeStyle = contextColor
  ctx.fillStyle = contextColor
  ctx.lineWidth = Math.max(0.15, 0.8 / scale)
  for (var i = 0; i < pcbdata.footprints.length; i++) {
    var footprint = pcbdata.footprints[i]
    if (footprint.layer != canvasdict.layer || selected.has(i)) {
      continue
    }
    for (var pad of footprint.pads) {
      if (pad.layers.includes(canvasdict.layer)) {
        drawPad(ctx, pad, contextColor, true)
      }
    }
  }
  ctx.restore()
}

function drawPrintSelectedFootprints(canvasdict, entry) {
  clearCanvas(canvasdict.highlight)
  var ctx = canvasdict.highlight.getContext("2d")
  var scale = canvasdict.transform.s * canvasdict.transform.zoom
  var style = getComputedStyle(topmostdiv)
  var colors = {
    pad: style.getPropertyValue("--pad-color-highlight"),
    padHole: style.getPropertyValue("--pad-hole-color"),
    outline: style.getPropertyValue("--pin1-outline-color-highlight"),
  }
  ctx.lineWidth = 3 / scale
  var previousRenderPads = settings.renderPads
  settings.renderPads = true
  try {
    for (var ref of entry) {
      var footprint = pcbdata.footprints[ref[1]]
      if (footprint.layer == canvasdict.layer) {
        drawFootprint(
          ctx,
          canvasdict.layer,
          scale,
          footprint,
          colors,
          false,
          false,
        )
      }
    }
  } finally {
    settings.renderPads = previousRenderPads
  }
}

function drawPrintCallouts(canvasdict, entry) {
  var ctx = canvasdict.highlight.getContext("2d")
  var scale = canvasdict.transform.s * canvasdict.transform.zoom
  for (var ref of entry) {
    var footprint = pcbdata.footprints[ref[1]]
    if (footprint.layer != canvasdict.layer) {
      continue
    }
    var bbox = footprint.bbox
    var pad = Math.max(0.8, 5 / scale)
    ctx.save()
    ctx.translate(...bbox.pos)
    ctx.rotate(deg2rad(-bbox.angle))
    ctx.translate(bbox.relpos[0] - pad, bbox.relpos[1] - pad)
    ctx.lineWidth = 6 / scale
    ctx.strokeStyle = "white"
    ctx.strokeRect(0, 0, bbox.size[0] + 2 * pad, bbox.size[1] + 2 * pad)
    ctx.lineWidth = 2.2 / scale
    ctx.strokeStyle = "black"
    ctx.setLineDash([5 / scale, 3 / scale])
    ctx.strokeRect(0, 0, bbox.size[0] + 2 * pad, bbox.size[1] + 2 * pad)
    ctx.setLineDash([])
    ctx.restore()
  }
}

function createBoardPanel(layer, entry) {
  var panel = document.createElement("section")
  panel.className = "board-panel"

  var title = document.createElement("div")
  title.className = "board-title"
  title.textContent = layerLabel(layer)
  panel.appendChild(title)

  var stack = document.createElement("div")
  stack.className = "canvas-stack"
  panel.appendChild(stack)

  return {
    panel: panel,
    stack: stack,
    canvasdict: makeCanvasDict(layer, stack),
    entry: entry,
  }
}

function createPage(entry, index, total) {
  var page = document.createElement("article")
  page.className = "assembly-page"

  var header = document.createElement("header")
  header.className = "page-header"

  var titleBlock = document.createElement("div")
  var title = document.createElement("h2")
  title.className = "page-title"
  title.textContent = titleForEntry(entry)
  var subtitle = document.createElement("div")
  subtitle.className = "page-subtitle"
  subtitle.textContent = subtitleForEntry(entry)
  titleBlock.appendChild(title)
  if (subtitle.textContent) {
    titleBlock.appendChild(subtitle)
  }

  var number = document.createElement("div")
  number.className = "page-number"
  number.textContent = (index + 1) + " / " + total + " - " + projectTitle()

  header.appendChild(titleBlock)
  header.appendChild(number)
  page.appendChild(header)

  var boards = document.createElement("div")
  boards.className = "boards"
  var layers = layersToRender(entry)
  if (layers.length > 1) {
    boards.classList.add("both-sides")
  }
  var pageRenderJobs = []
  for (var layer of layers) {
    var boardPanel = createBoardPanel(layer, entry)
    boards.appendChild(boardPanel.panel)
    pageRenderJobs.push(boardPanel)
  }
  page.appendChild(boards)

  return {
    page: page,
    renderJobs: pageRenderJobs,
  }
}

function renderAllBoards() {
  for (var job of renderJobs) {
    renderCanvasDict(job.canvasdict, job.stack, job.entry)
  }
}

function scheduleTwoPassRender() {
  renderAllBoards()
  scheduleRenderAllBoards()
  window.setTimeout(renderAllBoards, 60)
}

function populateDocumentMetadata(entries) {
  var title = projectTitle()
  document.getElementById("document-title").textContent =
    title + " Assembly BOM"

  var meta = []
  if (pcbdata.metadata.revision) {
    meta.push("Rev: " + pcbdata.metadata.revision)
  }
  if (pcbdata.metadata.company) {
    meta.push(pcbdata.metadata.company)
  }
  if (pcbdata.metadata.date) {
    meta.push(pcbdata.metadata.date)
  }
  if (pcbdata.metadata.variant) {
    meta.push("Variant: " + pcbdata.metadata.variant)
  }
  document.getElementById("document-meta").textContent = meta.join(" | ")
  document.getElementById("document-count").textContent =
    entries.length + " printable pages"
  document.title = title + " Assembly BOM"
}

function initPrintPage(entries) {
  var pages = document.getElementById("pages")
  populateDocumentMetadata(entries)

  if (entries.length == 0) {
    var empty = document.createElement("div")
    empty.className = "empty-state"
    empty.textContent = "No BOM rows matched the printable output settings."
    pages.appendChild(empty)
    return
  }

  renderJobs = []
  for (var i = 0; i < entries.length; i++) {
    var page = createPage(entries[i], i, entries.length)
    pages.appendChild(page.page)
    renderJobs = renderJobs.concat(page.renderJobs)
  }

  renderAllBoards()
}

function rebuildPrintPage() {
  var entries = getPrintableBomList()
  autoEntriesNeedBothSides =
    activeLayerView == "auto" &&
    entries.some((entry) => entryUsesBothSides(entry))
  updatePageSizeCss()
  applyLayoutClasses()
  var pages = document.getElementById("pages")
  while (pages.firstChild) {
    pages.removeChild(pages.firstChild)
  }
  renderJobs = []
  initPrintPage(entries)
  scheduleRenderAllBoards()
}

function initControls() {
  var sideControl = document.getElementById("side-control")
  var orientationControl = document.getElementById("orientation-control")
  var colorControl = document.getElementById("color-control")

  sideControl.value = activeLayerView
  orientationControl.value = activeOrientation
  colorControl.value = activeColorMode

  sideControl.addEventListener("change", function () {
    activeLayerView = sideControl.value
    rebuildPrintPage()
  })
  orientationControl.addEventListener("change", function () {
    activeOrientation = orientationControl.value
    rebuildPrintPage()
  })
  colorControl.addEventListener("change", function () {
    activeColorMode = colorControl.value
    applyLayoutClasses()
    scheduleRenderAllBoards()
  })
}

window.onload = function () {
  initControls()
  window.addEventListener("resize", function () {
    scheduleTwoPassRender()
  })
  window.addEventListener("beforeprint", function () {
    setPrintRendering(true)
    scheduleTwoPassRender()
  })
  window.addEventListener("afterprint", function () {
    setPrintRendering(false)
    scheduleTwoPassRender()
  })
  if (window.matchMedia) {
    var printMedia = window.matchMedia("print")
    var onPrintMediaChange = function (event) {
      setPrintRendering(event.matches)
      scheduleTwoPassRender()
    }
    if (printMedia.addEventListener) {
      printMedia.addEventListener("change", onPrintMediaChange)
    } else if (printMedia.addListener) {
      printMedia.addListener(onPrintMediaChange)
    }
  }
  rebuildPrintPage()
}
