"use strict";

(() => {
  const element = (id) => document.getElementById(id);
  const state = { invitation: "", document: null, consentNonce: "", session: "", withdrawal: "", assignment: null, images: [], busy: false, epoch: 0, abort: new AbortController() };
  const labels = {
    "blind-recognition": [
      ["animal_open_text", "What animal do you see?", "text"],
      ["mobile_object_open_text", "What mobile object do you see?", "text"],
      ["relation_open_text", "How are they related?", "text"],
      ["recognition_confidence", "Confidence (0 to 100)", "confidence"],
    ],
    "prompt-aware-criteria": [
      ["animal_defects", "Animal defects", "text"],
      ["object_defects", "Object defects", "text"],
      ["interaction_defects", "Interaction defects", "text"],
      ["animal_rating_1_to_5", "Animal rating (1 to 5)", "rating"],
      ["object_rating_1_to_5", "Object rating (1 to 5)", "rating"],
      ["interaction_rating_1_to_5", "Interaction rating (1 to 5)", "rating"],
      ["criterion_confidence", "Confidence (0 to 100)", "confidence"],
    ],
    "pairwise-preference": [["pairwise_winner", "Which image do you prefer?", "choice"]],
  };

  function announce(message, failed = false) {
    element("error").hidden = !failed;
    element(failed ? "error" : "status").textContent = message;
    if (!failed) element("error").textContent = "";
  }

  async function api(path, token, value, image = false) {
    const epoch = state.epoch;
    const headers = { Authorization: `Bearer ${token}` };
    if (value !== undefined) headers["Content-Type"] = "application/json";
    const response = await fetch(path, {
      method: value === undefined ? "GET" : "POST", headers,
      body: value === undefined ? undefined : JSON.stringify(value),
      credentials: "omit", cache: "no-store", redirect: "error", referrerPolicy: "no-referrer",
      signal: state.abort.signal,
    });
    if (!response.ok) {
      const error = new Error(response.status === 403
        ? "This code or task is unavailable, not ready, or expired."
        : response.status === 429 ? "Too many requests. Wait one minute and retry."
        : "The request could not be accepted. Check your entries and retry.");
      error.status = response.status;
      throw error;
    }
    const result = image ? await response.blob() : await response.json();
    if (epoch !== state.epoch) throw new Error("The page was cleared. No returned code has been retained.");
    return result;
  }

  function clearImages() {
    state.images.forEach((url) => URL.revokeObjectURL(url));
    state.images = [];
    element("images").replaceChildren();
  }

  function clearAssignment() {
    state.assignment = null;
    element("assignment-section").hidden = true;
    element("response-fields").replaceChildren();
    element("task-prompt").textContent = "";
    element("task-prompt").hidden = true;
    element("stage-instructions").textContent = "";
    clearImages();
  }

  function forget() {
    state.epoch += 1;
    state.abort.abort();
    state.abort = new AbortController();
    state.invitation = state.consentNonce = state.session = state.withdrawal = "";
    state.document = null;
    clearAssignment();
    document.querySelectorAll("form").forEach((form) => form.reset());
    element("withdrawal-record").value = "";
    element("consent-text").textContent = element("consent-version").textContent = "";
    ["consent-section", "assignment-section", "recovery-section"].forEach((id) => { element(id).hidden = true; });
    element("invitation-section").hidden = false;
  }

  async function controlled(action) {
    if (state.busy) return;
    state.busy = true;
    document.querySelectorAll("button").forEach((button) => { button.disabled = true; });
    element("error").hidden = true;
    try { await action(); }
    catch (error) { announce(error.message || "The request failed. You can retry.", true); }
    finally {
      state.busy = false;
      document.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    }
  }

  async function showAssignment(view) {
    clearAssignment();
    element("task-prompt").textContent = view.prompt || "";
    element("task-prompt").hidden = !view.prompt;
    element("stage-instructions").textContent = view.next_stage === "blind-recognition"
      ? "Describe the image before reading its prompt. Your response locks when submitted."
      : view.next_stage === "prompt-aware-criteria" ? "Consider the displayed prompt and rate the image."
      : "Compare image A with image B. You may choose a tie.";
    for (const [index, imageId] of view.image_ids.entries()) {
      let blob;
      try {
        blob = await api(`/api/assignments/${view.assignment_id}/media/${imageId}`, state.session, undefined, true);
      } catch (error) {
        clearAssignment();
        throw error;
      }
      const url = URL.createObjectURL(blob);
      state.images.push(url);
      const figure = document.createElement("figure");
      const image = document.createElement("img");
      image.src = url;
      image.alt = `Study image ${index === 0 ? "A" : "B"}`;
      const caption = document.createElement("figcaption");
      caption.textContent = image.alt;
      figure.append(image, caption);
      element("images").append(figure);
    }
    for (const [name, title, kind] of labels[view.next_stage]) {
      const label = document.createElement("label");
      label.htmlFor = name;
      label.textContent = title;
      const input = document.createElement(kind === "choice" ? "select" : kind === "text" ? "textarea" : "input");
      input.id = name;
      input.name = name;
      input.required = true;
      if (kind === "choice") {
        for (const [value, text] of [["", "Choose a response"], ["A", "Image A"], ["B", "Image B"], ["tie", "Tie"]]) {
          const option = document.createElement("option");
          option.value = value;
          option.textContent = text;
          input.append(option);
        }
      } else if (kind !== "text") {
        input.type = "number";
        input.min = kind === "rating" ? "1" : "0";
        input.max = kind === "rating" ? "5" : "100";
        input.step = "1";
      } else { input.maxLength = 1000; }
      element("response-fields").append(label, input);
    }
    state.assignment = view;
    element("assignment-section").hidden = false;
    element("assignment-heading").focus();
    announce("A task is ready. All response fields start empty.");
  }

  async function loadNext() {
    clearAssignment();
    const { assignment_ids: ids } = await api("/api/assignments", state.session);
    let unavailable = false;
    for (const identifier of ids) {
      let view;
      try { view = await api(`/api/assignments/${identifier}`, state.session); }
      catch (error) {
        if (error.status === 403) { unavailable = true; continue; }
        throw error;
      }
      if (view.next_stage) { await showAssignment(view); return; }
    }
    clearAssignment();
    announce(unavailable ? "No task is available. The session may have expired or a prerequisite is incomplete."
      : "All assigned fictional responses are locked. Keep your withdrawal code if you want to erase them later.");
  }

  element("invitation-form").addEventListener("submit", (event) => {
    event.preventDefault();
    controlled(async () => {
      state.invitation = element("invitation-code").value.trim();
      state.document = await api("/api/consent", state.invitation);
      state.consentNonce = crypto.randomUUID();
      element("invitation-code").value = "";
      element("consent-text").textContent = state.document.text;
      element("consent-version").textContent = `Information version: ${state.document.version}`;
      element("consent-accepted").checked = false;
      element("consent-section").hidden = false;
      element("invitation-section").hidden = true;
      element("consent-accepted").focus();
      announce("Read the information and choose whether to continue.");
    });
  });

  element("consent-form").addEventListener("submit", (event) => {
    event.preventDefault();
    controlled(async () => {
      if (!state.document || !element("consent-accepted").checked) throw new Error("Explicit acceptance is required.");
      let grant;
      try {
        grant = await api("/api/consent", state.invitation, {
          version: state.document.version, document_hash: state.document.sha256, accepted: true,
          request_nonce: state.consentNonce,
        });
      } catch (_) {
        throw new Error("Could not confirm delivery. Acceptance may already be recorded. Keep this page open and retry the same acceptance within one minute. After that window or a server restart, this demonstration cannot recover missing codes.");
      }
      state.session = grant.session_token;
      state.withdrawal = grant.withdrawal_token;
      state.invitation = state.consentNonce = "";
      element("withdrawal-record").value = state.withdrawal;
      element("withdrawal-code").value = state.withdrawal;
      element("withdrawal-deadline").textContent = `Withdrawal deadline: ${new Date(grant.withdrawal_deadline * 1000).toLocaleString()}`;
      element("consent-section").hidden = true;
      element("recovery-section").hidden = false;
      await loadNext();
    });
  });

  element("response-form").addEventListener("submit", (event) => {
    event.preventDefault();
    controlled(async () => {
      if (!state.assignment) throw new Error("Load an available task first.");
      const response = {};
      for (const [name, , kind] of labels[state.assignment.next_stage]) {
        response[name] = kind === "rating" || kind === "confidence" ? Number(element(name).value) : element(name).value;
      }
      await api(`/api/assignments/${state.assignment.assignment_id}/responses`, state.session,
        { stage: state.assignment.next_stage, response });
      await loadNext();
    });
  });

  element("withdrawal-form").addEventListener("submit", (event) => {
    event.preventDefault();
    controlled(async () => {
      if (!element("withdrawal-confirmed").checked) throw new Error("Confirm withdrawal first.");
      const receipt = await api("/api/withdraw", element("withdrawal-code").value.trim(), {});
      forget();
      announce(`Withdrawal completed: ${receipt.responses_erased} fictional responses erased from the active store. External copies are not certified erased.`);
    });
  });

  element("next-assignment").addEventListener("click", () => controlled(loadNext));
  element("copy-code").addEventListener("click", () => controlled(async () => {
    try { await navigator.clipboard.writeText(state.withdrawal); announce("Withdrawal code copied."); }
    catch (_) {
      element("withdrawal-record").focus();
      element("withdrawal-record").select();
      announce("The code is selected. Use your keyboard's copy command.");
    }
  }));
  element("forget-page").addEventListener("click", () => {
    forget();
    announce("Displayed codes cleared. Saved responses remain until withdrawn. No session has been revoked.");
    element("invitation-code").focus();
  });
  window.addEventListener("pagehide", forget);
})();
