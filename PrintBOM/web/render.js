/* PrintBOM board rendering helpers. */

function deg2rad(deg) {
  return deg * Math.PI / 180
}

function calcFontPoint(linepoint, text, offsetx, offsety, tilt) {
  var point = [
    linepoint[0] * text.width + offsetx,
    linepoint[1] * text.height + offsety,
  ]
  point[0] -= (linepoint[1] + 0.5 * (1 + text.justify[0])) *
    text.height * tilt
  return point
}

function drawText(ctx, text, color) {
  if ("ref" in text && !settings.renderReferences) return
  if ("val" in text && !settings.renderValues) return
  ctx.save()
  ctx.fillStyle = color
  ctx.strokeStyle = color
  ctx.lineCap = "round"
  ctx.lineJoin = "round"
  if ("svgpath" in text) {
    if ("thickness" in text) {
      ctx.lineWidth = text.thickness
      ctx.stroke(new Path2D(text.svgpath))
    } else if ("fillrule" in text) {
      ctx.fill(new Path2D(text.svgpath), text.fillrule)
    }
    ctx.restore()
    return
  }
  ctx.lineWidth = text.thickness
  if ("polygons" in text) {
    ctx.fill(getPolygonsPath(text))
    ctx.restore()
    return
  }
  ctx.translate(...text.pos)
  ctx.translate(text.thickness * 0.5, 0)
  var angle = -text.angle
  if (text.attr.includes("mirrored")) {
    ctx.scale(-1, 1)
    angle = -angle
  }
  var tilt = text.attr.includes("italic") ? 0.125 : 0
  var interline = text.height * 1.5 + text.thickness
  var txt = text.text.split("\n")
  if (txt[txt.length - 1] == "") txt.pop()
  ctx.rotate(deg2rad(angle))
  var offsety = (1 - text.justify[1]) / 2 * text.height
  offsety -= (txt.length - 1) * (text.justify[1] + 1) / 2 * interline
  for (var i in txt) {
    var lineWidth = text.thickness + interline / 2 * tilt
    for (var j = 0; j < txt[i].length; j++) {
      if (txt[i][j] == "\t") {
        var fourSpaces = 4 * pcbdata.font_data[" "].w * text.width
        lineWidth += fourSpaces - lineWidth % fourSpaces
      } else {
        if (txt[i][j] == "~") {
          j++
          if (j == txt[i].length) break
        }
        lineWidth += pcbdata.font_data[txt[i][j]].w * text.width
      }
    }
    var offsetx = -lineWidth * (text.justify[0] + 1) / 2
    var lastHadOverbar = false
    var inOverbar = false
    for (var k = 0; k < txt[i].length; k++) {
      if (config.kicad_text_formatting) {
        if (txt[i][k] == "\t") {
          var tabSpaces = 4 * pcbdata.font_data[" "].w * text.width
          offsetx += tabSpaces - offsetx % tabSpaces
          continue
        } else if (txt[i][k] == "~") {
          k++
          if (k == txt[i].length) break
          if (txt[i][k] != "~") {
            inOverbar = !inOverbar
          }
        }
      }
      var glyph = pcbdata.font_data[txt[i][k]]
      if (!glyph) continue
      if (inOverbar) {
        var overbarStart = [offsetx, -text.height * 1.4 + offsety]
        var overbarEnd = [
          offsetx + text.width * glyph.w,
          overbarStart[1],
        ]
        if (!lastHadOverbar) {
          overbarStart[0] += text.height * 1.4 * tilt
          lastHadOverbar = true
        }
        ctx.beginPath()
        ctx.moveTo(...overbarStart)
        ctx.lineTo(...overbarEnd)
        ctx.stroke()
      } else {
        lastHadOverbar = false
      }
      for (var line of glyph.l) {
        ctx.beginPath()
        ctx.moveTo(...calcFontPoint(line[0], text, offsetx, offsety, tilt))
        for (var n = 1; n < line.length; n++) {
          ctx.lineTo(...calcFontPoint(line[n], text, offsetx, offsety, tilt))
        }
        ctx.stroke()
      }
      offsetx += glyph.w * text.width
    }
    offsety += interline
  }
  ctx.restore()
}

function drawedge(ctx, scalefactor, edge, color) {
  ctx.strokeStyle = color
  ctx.fillStyle = color
  ctx.lineWidth = Math.max(1 / scalefactor, edge.width)
  ctx.lineCap = "round"
  ctx.lineJoin = "round"
  if ("svgpath" in edge) {
    ctx.stroke(new Path2D(edge.svgpath))
    return
  }
  ctx.beginPath()
  if (edge.type == "segment") {
    ctx.moveTo(...edge.start)
    ctx.lineTo(...edge.end)
  }
  if (edge.type == "rect") {
    ctx.moveTo(...edge.start)
    ctx.lineTo(edge.start[0], edge.end[1])
    ctx.lineTo(...edge.end)
    ctx.lineTo(edge.end[0], edge.start[1])
    ctx.lineTo(...edge.start)
  }
  if (edge.type == "arc") {
    ctx.arc(
      ...edge.start,
      edge.radius,
      deg2rad(edge.startangle),
      deg2rad(edge.endangle),
    )
  }
  if (edge.type == "circle") {
    ctx.arc(...edge.start, edge.radius, 0, 2 * Math.PI)
    ctx.closePath()
  }
  if (edge.type == "curve") {
    ctx.moveTo(...edge.start)
    ctx.bezierCurveTo(...edge.cpa, ...edge.cpb, ...edge.end)
  }
  if ("filled" in edge && edge.filled) {
    ctx.fill()
  } else {
    ctx.stroke()
  }
}

function getChamferedRectPath(size, radius, chamfpos, chamfratio) {
  var path = new Path2D()
  var width = size[0]
  var height = size[1]
  var x = width * -0.5
  var y = height * -0.5
  var chamfOffset = Math.min(width, height) * chamfratio
  path.moveTo(x, 0)
  if (chamfpos & 4) {
    path.lineTo(x, y + height - chamfOffset)
    path.lineTo(x + chamfOffset, y + height)
    path.lineTo(0, y + height)
  } else {
    path.arcTo(x, y + height, x + width, y + height, radius)
  }
  if (chamfpos & 8) {
    path.lineTo(x + width - chamfOffset, y + height)
    path.lineTo(x + width, y + height - chamfOffset)
    path.lineTo(x + width, 0)
  } else {
    path.arcTo(x + width, y + height, x + width, y, radius)
  }
  if (chamfpos & 2) {
    path.lineTo(x + width, y + chamfOffset)
    path.lineTo(x + width - chamfOffset, y)
    path.lineTo(0, y)
  } else {
    path.arcTo(x + width, y, x, y, radius)
  }
  if (chamfpos & 1) {
    path.lineTo(x + chamfOffset, y)
    path.lineTo(x, y + chamfOffset)
    path.lineTo(x, 0)
  } else {
    path.arcTo(x, y, x, y + height, radius)
  }
  path.closePath()
  return path
}

function getOblongPath(size) {
  return getChamferedRectPath(size, Math.min(size[0], size[1]) / 2, 0, 0)
}

function getPolygonsPath(shape) {
  if (shape.path2d) {
    return shape.path2d
  }
  if ("svgpath" in shape) {
    shape.path2d = new Path2D(shape.svgpath)
  } else {
    var path = new Path2D()
    for (var polygon of shape.polygons) {
      path.moveTo(...polygon[0])
      for (var i = 1; i < polygon.length; i++) {
        path.lineTo(...polygon[i])
      }
      path.closePath()
    }
    shape.path2d = path
  }
  return shape.path2d
}

function drawPolygonShape(ctx, scalefactor, shape, color) {
  ctx.save()
  if (!("svgpath" in shape)) {
    ctx.translate(...shape.pos)
    ctx.rotate(deg2rad(-shape.angle))
  }
  if ("filled" in shape && !shape.filled) {
    ctx.strokeStyle = color
    ctx.lineWidth = Math.max(1 / scalefactor, shape.width)
    ctx.lineCap = "round"
    ctx.lineJoin = "round"
    ctx.stroke(getPolygonsPath(shape))
  } else {
    ctx.fillStyle = color
    ctx.fill(getPolygonsPath(shape))
  }
  ctx.restore()
}

function drawDrawing(ctx, scalefactor, drawing, color) {
  if (["segment", "arc", "circle", "curve", "rect"].includes(drawing.type)) {
    drawedge(ctx, scalefactor, drawing, color)
  } else if (drawing.type == "polygon") {
    drawPolygonShape(ctx, scalefactor, drawing, color)
  } else {
    drawText(ctx, drawing, color)
  }
}

function getCirclePath(radius) {
  var path = new Path2D()
  path.arc(0, 0, radius, 0, 2 * Math.PI)
  path.closePath()
  return path
}

function getCachedPadPath(pad) {
  if (!pad.path2d) {
    if (pad.shape == "rect") {
      pad.path2d = new Path2D()
      pad.path2d.rect(...pad.size.map((c) => -c * 0.5), ...pad.size)
    } else if (pad.shape == "oval") {
      pad.path2d = getOblongPath(pad.size)
    } else if (pad.shape == "circle") {
      pad.path2d = getCirclePath(pad.size[0] / 2)
    } else if (pad.shape == "roundrect") {
      pad.path2d = getChamferedRectPath(pad.size, pad.radius, 0, 0)
    } else if (pad.shape == "chamfrect") {
      pad.path2d = getChamferedRectPath(
        pad.size,
        pad.radius,
        pad.chamfpos,
        pad.chamfratio,
      )
    } else if (pad.shape == "custom") {
      pad.path2d = getPolygonsPath(pad)
    }
  }
  return pad.path2d
}

function drawPad(ctx, pad, color, outline) {
  ctx.save()
  ctx.translate(...pad.pos)
  ctx.rotate(-deg2rad(pad.angle))
  if (pad.offset) {
    ctx.translate(...pad.offset)
  }
  ctx.fillStyle = color
  ctx.strokeStyle = color
  var path = getCachedPadPath(pad)
  if (outline) {
    ctx.stroke(path)
  } else {
    ctx.fill(path)
  }
  ctx.restore()
}

function drawPadHole(ctx, pad, padHoleColor) {
  if (pad.type != "th") return
  ctx.save()
  ctx.translate(...pad.pos)
  ctx.rotate(-deg2rad(pad.angle))
  ctx.fillStyle = padHoleColor
  if (pad.drillshape == "oblong") {
    ctx.fill(getOblongPath(pad.drillsize))
  } else if (pad.drillshape == "rect") {
    ctx.fill(getChamferedRectPath(pad.drillsize, 0, 0, 0))
  } else {
    ctx.fill(getCirclePath(pad.drillsize[0] / 2))
  }
  ctx.restore()
}

function drawFootprint(ctx, layer, scalefactor, footprint, colors, highlight, outline) {
  if (highlight && footprint.layer == layer) {
    ctx.save()
    ctx.globalAlpha = 0.2
    ctx.translate(...footprint.bbox.pos)
    ctx.rotate(deg2rad(-footprint.bbox.angle))
    ctx.translate(...footprint.bbox.relpos)
    ctx.fillStyle = colors.pad
    ctx.fillRect(0, 0, ...footprint.bbox.size)
    ctx.globalAlpha = 1
    ctx.strokeStyle = colors.pad
    ctx.lineWidth = 3 / scalefactor
    ctx.strokeRect(0, 0, ...footprint.bbox.size)
    ctx.restore()
  }

  for (var drawing of footprint.drawings) {
    if (drawing.layer == layer) {
      drawDrawing(ctx, scalefactor, drawing.drawing, colors.pad)
    }
  }

  ctx.lineWidth = 3 / scalefactor
  if (settings.renderPads) {
    for (var pad of footprint.pads) {
      if (pad.layers.includes(layer)) {
        drawPad(ctx, pad, colors.pad, outline)
        if (
          pad.pin1 &&
          settings.highlightpin1 == "all"
        ) {
          drawPad(ctx, pad, colors.outline, true)
        }
      }
    }
    for (var holePad of footprint.pads) {
      drawPadHole(ctx, holePad, colors.padHole)
    }
  }
}

function drawEdgeCuts(canvas, scalefactor) {
  var ctx = canvas.getContext("2d")
  var edgecolor = getComputedStyle(topmostdiv)
    .getPropertyValue("--pcb-edge-color")
  for (var edge of pcbdata.edges) {
    drawDrawing(ctx, scalefactor, edge, edgecolor)
  }
}

function clearCanvas(canvas, color = null) {
  var ctx = canvas.getContext("2d")
  ctx.save()
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  if (color) {
    ctx.fillStyle = color
    ctx.fillRect(0, 0, canvas.width, canvas.height)
  } else {
    ctx.clearRect(0, 0, canvas.width, canvas.height)
  }
  ctx.restore()
}

function prepareCanvas(canvas, flip, transform) {
  var ctx = canvas.getContext("2d")
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.scale(transform.zoom, transform.zoom)
  ctx.translate(transform.panx, transform.pany)
  if (flip) {
    ctx.scale(-1, 1)
  }
  ctx.translate(transform.x, transform.y)
  ctx.rotate(
    deg2rad(
      settings.boardRotation +
        (flip && settings.offsetBackRotation ? -180 : 0),
    ),
  )
  ctx.scale(transform.s, transform.s)
}

function prepareLayer(canvasdict) {
  var flip = canvasdict.layer === "B"
  for (var c of ["bg", "fab", "silk", "highlight"]) {
    prepareCanvas(canvasdict[c], flip, canvasdict.transform)
  }
}

function rotateVector(v, angle) {
  angle = deg2rad(angle)
  return [
    v[0] * Math.cos(angle) - v[1] * Math.sin(angle),
    v[0] * Math.sin(angle) + v[1] * Math.cos(angle),
  ]
}

function applyRotation(bbox, flip) {
  var corners = [
    [bbox.minx, bbox.miny],
    [bbox.minx, bbox.maxy],
    [bbox.maxx, bbox.miny],
    [bbox.maxx, bbox.maxy],
  ]
  corners = corners.map((v) =>
    rotateVector(
      v,
      settings.boardRotation +
        (flip && settings.offsetBackRotation ? -180 : 0),
    ),
  )
  return {
    minx: corners.reduce((a, v) => Math.min(a, v[0]), Infinity),
    miny: corners.reduce((a, v) => Math.min(a, v[1]), Infinity),
    maxx: corners.reduce((a, v) => Math.max(a, v[0]), -Infinity),
    maxy: corners.reduce((a, v) => Math.max(a, v[1]), -Infinity),
  }
}

function recalcLayerScale(layerdict, width, height) {
  var flip = layerdict.layer === "B"
  var bbox = applyRotation(pcbdata.edges_bbox, flip)
  var scalefactor = 0.98 * Math.min(
    width / (bbox.maxx - bbox.minx),
    height / (bbox.maxy - bbox.miny),
  )
  if (scalefactor < 0.1) {
    scalefactor = 1
  }
  layerdict.transform.s = scalefactor
  if (flip) {
    layerdict.transform.x = -((bbox.maxx + bbox.minx) * scalefactor + width) *
      0.5
  } else {
    layerdict.transform.x = -((bbox.maxx + bbox.minx) * scalefactor - width) *
      0.5
  }
  layerdict.transform.y = -((bbox.maxy + bbox.miny) * scalefactor - height) *
    0.5
  for (var c of ["bg", "fab", "silk", "highlight"]) {
    var canvas = layerdict[c]
    canvas.width = width
    canvas.height = height
    canvas.style.width = width / devicePixelRatio + "px"
    canvas.style.height = height / devicePixelRatio + "px"
  }
}
