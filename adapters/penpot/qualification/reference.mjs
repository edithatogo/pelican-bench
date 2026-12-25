// Trusted reference functions for Penpot's official MCP execute_code tool.
// Copy the required function definitions into execute_code, then call explicitly.
// These helpers neither implement an MCP server nor qualify the application.

export function inspectReference(penpot, checkpoint) {
  if (!checkpoint || typeof checkpoint !== "object" ||
      checkpoint.schema_version !== "0.1.0" || checkpoint.condition_id !== "penpot-app" ||
      typeof checkpoint.attempt_id !== "string" ||
      !/^[a-zA-Z0-9_-]{1,80}$/.test(checkpoint.attempt_id) ||
      !Array.isArray(checkpoint.shape_ids) || !checkpoint.shape_ids.length ||
      checkpoint.shape_ids.length > 1024 ||
      checkpoint.shape_ids.some((id) => typeof id !== "string" || !id || id.length > 128) ||
      new Set(checkpoint.shape_ids).size !== checkpoint.shape_ids.length ||
      !checkpoint.shape_ids.includes(checkpoint.frame_id) ||
      checkpoint.shape_ids.includes(checkpoint.board_id)) {
    throw new Error("Invalid or unsupported Penpot reference checkpoint");
  }
  if (penpot.currentFile?.id !== checkpoint.file_id ||
      penpot.currentPage?.id !== checkpoint.page_id) {
    throw new Error("Open the checkpoint's original Penpot file and page");
  }
  const board = penpot.currentPage.getShapeById(checkpoint.board_id);
  if (!board || board.type !== "board" ||
      board.name !== `PelicanBench-reference-${checkpoint.attempt_id}`) {
    throw new Error("Checkpoint board is missing or does not match the attempt");
  }
  const shapes = checkpoint.shape_ids.map((id) => {
    const shape = penpot.currentPage.getShapeById(id);
    if (!shape) throw new Error(`Checkpoint shape is missing: ${id}`);
    // Official ShapeBase.parent permits grouping while preserving board ancestry.
    // Bound malformed or stale graphs before exporting or mutating any shape.
    const visited = new Set([shape.id]);
    let parent = shape.parent;
    while (parent && parent.id !== board.id) {
      if (visited.has(parent.id) || visited.size >= 64) {
        throw new Error("Checkpoint shape ancestry is cyclic or exceeds the limit");
      }
      visited.add(parent.id);
      parent = parent.parent;
    }
    if (!parent) throw new Error(`Checkpoint shape is outside its original board: ${id}`);
    if (id === checkpoint.frame_id &&
        (shape.type !== "path" || shape.name !== "bicycle-frame")) {
      throw new Error("Checkpoint frame is not the original editable bicycle frame");
    }
    return shape;
  });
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

export async function createReference(penpot, attemptId, scenarioId = null) {
  if (!penpot.currentFile || !penpot.currentPage) {
    throw new Error("Open a disposable Penpot file before qualification");
  }
  if (typeof attemptId !== "string" || !/^[a-zA-Z0-9_-]{1,80}$/.test(attemptId)) {
    throw new Error("Use an explicit attempt ID containing letters, digits, - or _");
  }
  if (scenarioId !== null && ![
    "beach-footpath", "velodrome", "enduro-world-championships", "belgian-cobbled-classic",
  ].includes(scenarioId)) throw new Error("Unknown cycling scenario");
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
    // Native paths/ellipses keep the scene editable through the same official API.
    // These trusted helpers exercise plumbing; agents must author their own attempts.
    if (scenarioId !== null) {
      path("sky", "M0 0H640V480H0Z", "#dcecf2", null);
      if (scenarioId === "beach-footpath") {
        path("sea", "M0 230H640V335H0Z", "#5ca7bb", null);
        path("shore", "M0 315Q300 295 640 320V365H0Z", "#dfce9e", null);
        path("paved-footpath", "M0 355H640V480H0Z", "#bac3c4", null);
        path("path-edge", "M0 355H640 M0 470H640", null, "#f7f4ea", 8);
        path("waves", "M0 265Q80 250 160 265T320 265T480 265T640 265", null, "#e9f7f4", 4);
        ellipse("sun", 530, 30, 60, 60, "#f4d774", null);
      } else if (scenarioId === "velodrome") {
        path("stands", "M0 90H640V220H0Z", "#687a8e", null);
        path("seating", "M0 120H640 M0 160H640 M0 200H640", null, "#aab6c2", 8);
        ellipse("banked-oval", -50, 210, 740, 330, "#c69c65", null);
        ellipse("sprinter-line", -15, 232, 670, 280, null, "#c84747");
        ellipse("stayer-line", 15, 240, 610, 230, null, "#3f7fa1");
        ellipse("infield", 55, 250, 530, 150, "#759c91", "#e7e9df");
      } else if (scenarioId === "enduro-world-championships") {
        path("mountains", "M0 210L100 90L230 190L390 55L640 200V480H0Z", "#7e9b8d", null);
        path("forest-floor", "M0 300Q300 270 640 395V480H0Z", "#617f55", null);
        path("technical-trail", "M0 350Q340 330 640 440V480H0V440Z", "#aa8057", null);
        for (const x of [40, 95, 560, 610]) {
          path(`tree-trunk-${x}`, `M${x} 180V335`, null, "#705b42", 9);
          path(`tree-${x}`, `M${x} 130L${x-40} 240H${x+40}Z`, "#416b50", null);
        }
        path("course-tape", "M0 332L640 412 M0 458L350 478", null, "#f5ece1", 5);
        path("rock", "M45 427L61 404L83 413L90 432Z M535 465L548 445L575 451L580 470Z", "#777d76", null);
      } else {
        path("fields", "M0 230Q300 190 640 260V360H0Z", "#7e956d", null);
        for (const x of [25, 120, 530]) {
          path(`brick-house-${x}`, `M${x} 160H${x+75}V315H${x}Z`, "#a77860", null);
          path(`roof-${x}`, `M${x-10} 160L${x+37} 115L${x+85} 160Z`, "#5f646b", null);
          path(`windows-${x}`, `M${x+12} 180H${x+30}V210H${x+12}Z M${x+45} 180H${x+63}V210H${x+45}Z`, "#d9e0dd", null);
        }
        path("cobbled-road", "M0 350H640V480H0Z", "#787e80", null);
        for (let row = 0; row < 6; row += 1) {
          for (let col = 0; col < 16; col += 1) {
            const x = col * 43 - (row % 2) * 21;
            const y = 353 + row * 23;
            path(`cobble-${row}-${col}`, `M${x} ${y}h37v17h-37Z`, "#989d9b", null);
          }
        }
        path("race-barrier", "M8 348V312H90V348 M555 348V312H635V348", null, "#d7ddda", 4);
        path("flag-pole", "M20 300V210", null, "#6b706c", 3);
        path("flag-black", "M22 212H40V253H22Z", "#242a2c", null);
        path("flag-yellow", "M40 212H58V253H40Z", "#e5c54c", null);
        path("flag-red", "M58 212H76V253H58Z", "#bc4341", null);
      }
    }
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
    if (scenarioId === "enduro-world-championships") {
      path("suspension-fork", "M410 300L445 370 M418 299L453 370", null, "#526978", 6);
      path("rear-shock", "M295 300L310 310L295 320L315 330", null, "#758896", 4);
    }
    checkpoint = {
      schema_version: "0.1.0", condition_id: "penpot-app", attempt_id: attemptId,
      file_id: penpot.currentFile.id, page_id: penpot.currentPage.id,
      board_id: board.id, frame_id: frame.id, shape_ids: shapes.map((shape) => shape.id),
      ...(scenarioId === null ? {} : {
        experiment_id: "pelican-cycling-context/0.1", scenario_id: scenarioId,
        media_stage: "static-2d",
      }),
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

// A separate native prototype fixture; board transitions do not qualify video or playback.
export function inspectPrototypeReference(penpot, checkpoint) {
  if (!checkpoint || checkpoint.schema_version !== "0.1.0" ||
      checkpoint.condition_id !== "penpot-app" || checkpoint.attempt_id !== "native-prototype-transition" ||
      !Array.isArray(checkpoint.board_ids) || checkpoint.board_ids.length !== 2 ||
      new Set(checkpoint.board_ids).size !== 2 ||
      checkpoint.board_ids.some((id) => typeof id !== "string" || !id || id.length > 128)) {
    throw new Error("Invalid native prototype checkpoint");
  }
  if (penpot.currentFile?.id !== checkpoint.file_id || penpot.currentPage?.id !== checkpoint.page_id) {
    throw new Error("Open the prototype's original Penpot file and page");
  }
  const boards = checkpoint.board_ids.map((id, index) => {
    const shape = penpot.currentPage.getShapeById(id);
    const name = index === 0 ? "PelicanBench-prototype-start" : "PelicanBench-prototype-end";
    const colour = index === 0 ? "#2575c4" : "#db3545";
    if (!shape || shape.type !== "board" || shape.name !== name ||
        shape.x !== index * 400 || shape.y !== 0 || shape.width !== 320 || shape.height !== 240 ||
        shape.children.length !== 0 || shape.fills.length !== 1 ||
        shape.fills[0].fillColor !== colour || shape.fills[0].fillOpacity !== 1 || shape.strokes.length !== 0) {
      throw new Error("Native prototype board identity, geometry or style changed");
    }
    const interactions = shape.interactions.map((interaction) => {
      const action = interaction.action;
      return { trigger: interaction.trigger, delay: interaction.delay,
        action: { type: action.type, destination: action.destination?.id,
          preserveScrollPosition: action.preserveScrollPosition,
          animation: action.animation && { type: action.animation.type,
            duration: action.animation.duration, easing: action.animation.easing } } };
    });
    const expected = index === 0 ? [{ trigger: "after-delay", delay: 600,
      action: { type: "navigate-to", destination: checkpoint.board_ids[1], preserveScrollPosition: false,
        animation: { type: "dissolve", duration: 250, easing: "linear" } } }] : [];
    if (JSON.stringify(interactions) !== JSON.stringify(expected)) {
      throw new Error("Native prototype interaction differs from the declared transition");
    }
    return { id, name, type: shape.type, x: shape.x, y: shape.y, width: shape.width, height: shape.height,
      fills: shape.fills, strokes: shape.strokes, interactions };
  });
  return { schema_version: "0.1.0", condition_id: "penpot-app", attempt_id: "native-prototype-transition",
    file_id: checkpoint.file_id, page_id: checkpoint.page_id, board_ids: [...checkpoint.board_ids],
    application_version: String(penpot.version), application_qualified: false,
    evidence_kind: "reference-fixture", boards };
}

export async function createPrototypeReference(penpot) {
  if (!penpot.currentFile || !penpot.currentPage) throw new Error("Open a disposable Penpot file");
  if (["start", "end"].some((name) =>
    penpot.currentPage.findShapes({ name: `PelicanBench-prototype-${name}` }).length)) {
    throw new Error("Prototype attempt already exists; do not replace it");
  }
  const transaction = penpot.history.undoBlockBegin();
  let checkpoint;
  try {
    const boards = ["start", "end"].map((name, index) => {
      const board = penpot.createBoard();
      board.name = `PelicanBench-prototype-${name}`;
      board.x = index * 400; board.y = 0; board.resize(320, 240);
      board.fills = [{ fillColor: index === 0 ? "#2575c4" : "#db3545", fillOpacity: 1 }];
      board.strokes = [];
      return board;
    });
    boards[0].addInteraction("after-delay", { type: "navigate-to", destination: boards[1],
      preserveScrollPosition: false, animation: { type: "dissolve", duration: 250, easing: "linear" } }, 600);
    checkpoint = { schema_version: "0.1.0", condition_id: "penpot-app", attempt_id: "native-prototype-transition",
      file_id: penpot.currentFile.id, page_id: penpot.currentPage.id, board_ids: boards.map((board) => board.id) };
  } finally { penpot.history.undoBlockFinish(transaction); }
  await penpot.waitForSave(60000);
  return inspectPrototypeReference(penpot, checkpoint);
}
