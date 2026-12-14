// Trusted reference functions for Penpot's official MCP execute_code tool.
// Copy the required function definitions into execute_code, then call explicitly.
// These helpers neither implement an MCP server nor qualify the application.

export function inspectReference(penpot, checkpoint) {
  if (penpot.currentFile?.id !== checkpoint.file_id ||
      penpot.currentPage?.id !== checkpoint.page_id) {
    throw new Error("Open the checkpoint's original Penpot file and page");
  }
  const shapes = checkpoint.shape_ids.map((id) => {
    const shape = penpot.currentPage.getShapeById(id);
    if (!shape) throw new Error(`Checkpoint shape is missing: ${id}`);
    return shape;
  });
  const board = penpot.currentPage.getShapeById(checkpoint.board_id);
  if (!board) throw new Error("Checkpoint board is missing");
  return {
    ...checkpoint,
    application_version: String(penpot.version),
    application_qualified: false,
    evidence_kind: "reference-fixture",
    shapes: shapes.map((shape) => ({
      id: shape.id, name: shape.name, type: shape.type,
      x: shape.x, y: shape.y, width: shape.width, height: shape.height,
      fills: shape.fills, strokes: shape.strokes,
      ...(shape.type === "path" ? { d: shape.d } : {}),
    })),
    svg: penpot.generateMarkup([board], { type: "svg" }),
  };
}

export async function createReference(penpot, attemptId) {
  if (!penpot.currentFile || !penpot.currentPage) {
    throw new Error("Open a disposable Penpot file before qualification");
  }
  if (typeof attemptId !== "string" || !/^[a-zA-Z0-9_-]{1,80}$/.test(attemptId)) {
    throw new Error("Use an explicit attempt ID containing letters, digits, - or _");
  }
  const name = `PelicanBench-reference-${attemptId}`;
  if (penpot.currentPage.findShapes({ name }).length) {
    throw new Error("Attempt already exists; inspect it or use a new attempt ID");
  }
  const transaction = penpot.history.undoBlockBegin();
  let checkpoint;
  try {
    const board = penpot.createBoard();
    board.name = name;
    board.resize(640, 480);
    board.fills = [{ fillColor: "#ffffff", fillOpacity: 1 }];
    const shapes = [];
    const ellipse = (label, x, y, width, height, fill, stroke) => {
      const shape = penpot.createEllipse();
      shape.name = label;
      shape.x = x; shape.y = y; shape.resize(width, height);
      shape.fills = fill ? [{ fillColor: fill, fillOpacity: 1 }] : [];
      shape.strokes = stroke ? [{ strokeColor: stroke, strokeOpacity: 1,
        strokeWidth: 6, strokeStyle: "solid", strokeAlignment: "center" }] : [];
      board.appendChild(shape); shapes.push(shape);
      return shape;
    };
    const path = (label, d, fill, stroke, width = 6) => {
      const shape = penpot.createPath();
      shape.name = label; shape.d = d;
      shape.fills = fill ? [{ fillColor: fill, fillOpacity: 1 }] : [];
      shape.strokes = stroke ? [{ strokeColor: stroke, strokeOpacity: 1,
        strokeWidth: width, strokeStyle: "solid", strokeAlignment: "center" }] : [];
      board.appendChild(shape); shapes.push(shape);
      return shape;
    };
    ellipse("rear-wheel", 140, 300, 140, 140, null, "#263238");
    ellipse("front-wheel", 375, 300, 140, 140, null, "#263238");
    const frame = path("bicycle-frame",
      "M210 370 L280 280 L330 370 Z M280 280 L415 280 L330 370 M415 280 L445 370",
      null, "#2575c4", 10);
    path("handlebar", "M415 280 L405 250 L445 240", null, "#263238");
    path("seat", "M250 275 L305 275", null, "#263238", 10);
    ellipse("pelican-body", 245, 170, 150, 105, "#f6f2df", "#263238");
    path("neck", "M355 205 C400 175 352 125 380 90", null, "#f6f2df", 30);
    ellipse("pelican-head", 360, 70, 70, 60, "#f6f2df", "#263238");
    path("beak-and-pouch", "M415 93 L540 110 L420 135 Z", "#eba83d", "#263238");
    ellipse("eye", 400, 85, 8, 8, "#263238", null);
    path("leg-to-pedal", "M315 260 L305 315 L330 370", null, "#d98b32", 10);
    checkpoint = {
      schema_version: "0.1.0", condition_id: "penpot-app", attempt_id: attemptId,
      file_id: penpot.currentFile.id, page_id: penpot.currentPage.id,
      board_id: board.id, frame_id: frame.id, shape_ids: shapes.map((shape) => shape.id),
    };
  } finally {
    penpot.history.undoBlockFinish(transaction);
  }
  await penpot.waitForSave(60000);
  return inspectReference(penpot, checkpoint);
}

export async function editReference(penpot, checkpoint) {
  inspectReference(penpot, checkpoint);
  const frame = penpot.currentPage.getShapeById(checkpoint.frame_id);
  if (!frame || frame.type !== "path") throw new Error("Expected editable bicycle frame");
  const transaction = penpot.history.undoBlockBegin();
  try {
    frame.strokes = frame.strokes.map((stroke) => ({ ...stroke, strokeColor: "#db3545" }));
  } finally {
    penpot.history.undoBlockFinish(transaction);
  }
  await penpot.waitForSave(60000);
  return inspectReference(penpot, checkpoint);
}
