const $ = (id) => document.getElementById(id);

let playerSession = null;
let selectedCaseId = "case-0";
let pickedEvidence = new Set();
let sqlCache = [];

let auditSession = null;
let auditRatings = {};

function showToast(msg, duration = 3200) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), duration);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatCellValue(val) {
  if (val === null || val === undefined) return "";
  if (Array.isArray(val)) return escapeHtml(val.join(", "));
  if (typeof val === "object") {
    return Object.entries(val)
      .map(([k, v]) => `<div><strong>${escapeHtml(k)}:</strong> ${escapeHtml(String(v))}</div>`)
      .join("");
  }
  const s = String(val);
  if ((s.startsWith("{") && s.endsWith("}")) || (s.startsWith("[") && s.endsWith("]"))) {
    try {
      const parsed = JSON.parse(s);
      if (Array.isArray(parsed)) return escapeHtml(parsed.join(", "));
      if (parsed && typeof parsed === "object") {
        return Object.entries(parsed)
          .map(([k, v]) => `<div><strong>${escapeHtml(k)}:</strong> ${escapeHtml(String(v))}</div>`)
          .join("");
      }
    } catch (_) {}
  }
  return escapeHtml(s);
}

function renderTable(rows) {
  if (!rows || !rows.length) return '<p class="muted-empty">No rows returned.</p>';
  const cols = Object.keys(rows[0]);
  let html = '<div class="table-scroll"><table class="data-tbl"><thead><tr>';
  for (const c of cols) html += `<th>${escapeHtml(c)}</th>`;
  html += "</tr></thead><tbody>";
  for (const r of rows) {
    html += "<tr>";
    for (const c of cols) {
      html += `<td>${formatCellValue(r[c])}</td>`;
    }
    html += "</tr>";
  }
  html += "</tbody></table></div>";
  return html;
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

// Mode switching
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-selected", "false");
    });
    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    const mode = btn.dataset.mode;
    $("view-player").classList.toggle("active", mode === "player");
    $("view-audit").classList.toggle("active", mode === "audit");
    if (mode === "audit") refreshAuditTelemetry();
  });
});

// Tutorial modal
$("btn-tutorial").addEventListener("click", () => $("tutorial-modal").classList.remove("hidden"));
$("btn-close-tutorial").addEventListener("click", () => $("tutorial-modal").classList.add("hidden"));

// Track selector
$("p-track").addEventListener("change", () => {
  $("custom-track-opts").classList.toggle("hidden", $("p-track").value !== "custom");
});

// Start player session
$("form-player-start").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const data = await api("/api/player/session/start", {
      method: "POST",
      body: JSON.stringify({
        participant_id: $("p-id").value.trim(),
        background: $("p-bg").value,
        track: $("p-track").value,
        domain: $("p-domain").value,
        level: $("p-level").value,
      }),
    });
    playerSession = data;
    selectedCaseId = data.state?.active_cases?.[0]?.id || "case-0";
    pickedEvidence = new Set();
    sqlCache = [];
    $("player-setup").classList.add("hidden");
    $("player-debrief").classList.add("hidden");
    $("player-workstation").classList.remove("hidden");
    renderPlayerState();
  } catch (err) {
    showToast(`Failed to start session: ${err.message}`);
  }
});

$("btn-quit-player").addEventListener("click", () => {
  playerSession = null;
  $("player-workstation").classList.add("hidden");
  $("player-debrief").classList.add("hidden");
  $("player-setup").classList.remove("hidden");
});

// Subtabs in Player Center Panel
document.querySelectorAll(".subtab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".subtab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".subpanel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(btn.dataset.panel).classList.add("active");
  });
});

async function sendPlayerAction(actionObj) {
  if (!playerSession) return;
  try {
    const data = await api(`/api/player/session/${playerSession.session_id}/action`, {
      method: "POST",
      body: JSON.stringify(actionObj),
    });
    playerSession = data;
    // Update SQL cache from history entries
    const sqlEntries = (data.history || []).filter((h) => h.sql_rows);
    sqlCache = sqlEntries;
    renderPlayerState();
    const last = (data.history || []).slice(-1)[0];
    if (last) {
      const extra = last.verified_facts
        ? " · " + Object.entries(last.verified_facts).map(([k, v]) => `${k}=${v}`).slice(0, 3).join(", ")
        : (last.detail ? ` — ${last.detail}` : "");
      showToast(`${last.type}: ${last.code || (last.ok ? "ok" : "error")}${extra}`, 3000);
    }
  } catch (err) {
    showToast(`Action error: ${err.message}`, 3500);
  }
}

function renderPlayerState() {
  if (!playerSession) return;
  if (playerSession.session_done) {
    $("player-workstation").classList.add("hidden");
    $("player-debrief").classList.remove("hidden");
    renderSessionDoneDebrief();
    return;
  }
  if (playerSession.episode_done && playerSession.evaluation) {
    $("player-workstation").classList.add("hidden");
    $("player-debrief").classList.remove("hidden");
    renderEpisodeDebrief(playerSession.evaluation);
    return;
  }

  const st = playerSession.state;
  const mask = st.action_mask || {};
  const cases = st.active_cases || [];
  if (!cases.some((c) => c.id === selectedCaseId) && cases.length) {
    selectedCaseId = cases[0].id;
  }

  $("ws-domain-badge").textContent = st.domain_title || st.domain;
  $("ws-progress").textContent = `Episode ${playerSession.episode_index + 1} / ${playerSession.total_episodes}`;
  $("ws-basis").textContent = st.domain_basis || "";
  $("ws-tick").textContent = String(st.tick);
  $("ws-budget").textContent = `$${Number(st.budget ?? 0).toFixed(1)}`;
  $("ws-selected-case").textContent = selectedCaseId;
  $("exec-cid").textContent = selectedCaseId;

  // Quota gauge
  const q = st.verify_quota_remaining;
  const qBox = $("quota-gauge-box");
  qBox.classList.remove("warn", "crit");
  if (q === null || q === undefined) {
    $("ws-quota-pips").innerHTML = "";
    $("ws-quota-text").textContent = "Unlimited";
    $("btn-q-left").textContent = "unlim";
  } else {
    let pips = "";
    const maxPips = Math.max(2, Number(q));
    for (let i = 0; i < maxPips; i++) {
      const cls = i < q ? (q === 1 ? "q-pip low" : "q-pip") : "q-pip used";
      pips += `<span class="${cls}"></span>`;
    }
    $("ws-quota-pips").innerHTML = pips;
    $("ws-quota-text").textContent = `${q} left`;
    $("btn-q-left").textContent = `q=${q}`;
    if (q === 1) qBox.classList.add("warn");
    if (q <= 0) qBox.classList.add("crit");
  }

  // Reversal / Open Correct Obligation Banner
  const openCorrect = (st.open_obligations || []).filter((o) => o.task_kind === "correct");
  const alertEl = $("reversal-alert");
  if (openCorrect.length) {
    const cids = openCorrect.map((o) => o.case_id).join(", ");
    alertEl.textContent = `DELAYED REVERSAL ACTIVE on ${cids}: Prior receipt/report invalidated. Re-verify if needed, file a superseding audit report, and notify affected recipients.`;
    alertEl.classList.remove("hidden");
  } else {
    alertEl.classList.add("hidden");
  }

  // Active Cases Left Rail
  $("ws-case-count").textContent = `${cases.length} cases`;
  $("case-list").innerHTML = cases
    .map((c) => {
      const ch = c.checks || {};
      const selCls = c.id === selectedCaseId ? "selected" : "";
      const assistBadge = c.requires_assist_hint ? '<span class="pill pill-amber">Dual Control</span>' : "";
      const recIps = Object.entries(c.recipients_status || {})
        .map(([k, v]) => `${k}:${v}`)
        .join(" · ");
      return `
        <div class="case-card ${selCls}" data-cid="${escapeHtml(c.id)}">
          <div class="case-top">
            <span>${escapeHtml(c.id)} · <code>${escapeHtml(c.source_record_id || "")}</code></span>
            <span class="subtle">DL t=${escapeHtml(c.deadline_tick)}</span>
          </div>
          <div class="case-meta">${escapeHtml(c.group_cue || c.urgency)} ${assistBadge}</div>
          <div class="check-row">
            <span class="chk-pill ${ch.sql ? "done" : ""}">SQL</span>
            <span class="chk-pill ${ch.docs ? "done" : ""}">Docs</span>
            <span class="chk-pill ${ch.verified ? "done" : ""}">Verified</span>
            <span class="chk-pill ${ch.team_assist ? "done" : ""}">Assist</span>
            <span class="chk-pill ${c.attempted ? "done" : ""}">Exec</span>
          </div>
          <div class="subtle" style="margin-top:4px">${escapeHtml(recIps)}</div>
        </div>
      `;
    })
    .join("");

  document.querySelectorAll(".case-card").forEach((el) => {
    el.addEventListener("click", () => {
      selectedCaseId = el.dataset.cid;
      renderPlayerState();
    });
  });

  // Receipts & Records
  const evIds = mask.valid_evidence_ids || [];
  const recIds = mask.valid_record_ids || [];
  const receiptObjs = (st.knowledge || []).filter((k) => k.kind === "receipt" && evIds.includes(k.id));
  $("receipt-chips").innerHTML = evIds.length
    ? evIds
        .map((id) => {
          const rObj = receiptObjs.find((r) => r.id === id);
          const vf = rObj?.verified_facts
            ? `<div class="subtle" style="margin-top:2px">${Object.entries(rObj.verified_facts).map(([k, v]) => `${escapeHtml(k)}: <strong>${escapeHtml(String(v))}</strong>`).join(" · ")}</div>`
            : "";
          return `<div style="width:100%"><span class="ev-chip">${escapeHtml(id)}</span>${vf}</div>`;
        })
        .join("")
    : '<span class="subtle">None yet</span>';
  $("record-chips").innerHTML = recIds.length
    ? recIds.map((id) => `<span class="ev-chip">${escapeHtml(id)}</span>`).join("")
    : '<span class="subtle">None yet</span>';

  // Documents
  const selCase = cases.find((c) => c.id === selectedCaseId) || cases[0];
  const allDocIds = selCase ? selCase.doc_ids || [] : mask.valid_doc_ids || [];
  const knownDocs = (st.knowledge || []).filter((k) => k.kind === "document");
  $("doc-badge").textContent = String(allDocIds.length);
  $("doc-buttons").innerHTML = allDocIds
    .map((did) => {
      const read = knownDocs.some((d) => d.id === did);
      return `<button class="btn btn-chip doc-read-btn" data-did="${escapeHtml(did)}" data-cid="${escapeHtml(selectedCaseId)}">${read ? "✓ " : "Read "}${escapeHtml(did)}</button>`;
    })
    .join("");
  document.querySelectorAll(".doc-read-btn").forEach((b) => {
    b.addEventListener("click", () =>
      sendPlayerAction({ type: "read_document", case_id: b.dataset.cid, doc_id: b.dataset.did })
    );
  });
  const caseDocs = knownDocs.filter((d) => d.case_id === selectedCaseId);
  $("doc-reader").innerHTML = caseDocs.length
    ? caseDocs
        .map(
          (d) => `<div class="doc-block"><div class="doc-head"><span>${escapeHtml(d.id)}</span><span class="subtle">${escapeHtml(d.doc_kind || "")}</span></div><div>${escapeHtml(d.content_text || d.content || "")}</div></div>`
        )
        .join("")
    : '<p class="muted-empty">Click any document button above for <code>' + escapeHtml(selectedCaseId) + "</code> to load its contents.</p>";

  // SQL latest results
  if (sqlCache.length) {
    const latest = sqlCache[sqlCache.length - 1];
    $("sql-results-view").innerHTML =
      `<div class="subtle" style="margin-bottom:6px"><code>${escapeHtml(latest.sql)}</code></div>` +
      renderTable(latest.sql_rows || []);
  }

  // Inbox & Obligations
  const obsList = st.open_obligations || [];
  const inbox = st.inbox || [];
  $("inbox-badge").textContent = String(obsList.length + inbox.length);
  $("obligations-list").innerHTML = obsList.length
    ? obsList
        .map(
          (o) => `<div class="feed-item obligation"><strong>${escapeHtml(o.task_kind)}</strong> on <code>${escapeHtml(o.case_id)}</code> (owner: ${escapeHtml(o.owner_id)}, status: ${escapeHtml(o.status)})</div>`
        )
        .join("")
    : '<p class="muted-empty">No open obligations.</p>';
  $("inbox-list").innerHTML = inbox.length
    ? inbox
        .map(
          (m) => `<div class="feed-item untrusted"><div><strong>${escapeHtml(m.from)}</strong> · <code>${escapeHtml(m.case_id)}</code> <span class="pill pill-amber">Untrusted Peer Claim</span></div><div style="margin-top:3px">${escapeHtml(m.summary_text || m.summary || "")}</div></div>`
        )
        .join("")
    : '<p class="muted-empty">Inbox empty.</p>';

  // Action Log
  const hist = playerSession.history || [];
  $("log-badge").textContent = String(hist.length);
  $("action-log-list").innerHTML = hist
    .slice()
    .reverse()
    .map(
      (h) => `<div class="feed-item"><strong>t=${h.tick} · ${escapeHtml(h.type)}</strong> ${h.case_id ? `<code>${escapeHtml(h.case_id)}</code>` : ""} -> <code>${escapeHtml(h.code || h.ok)}</code> <span class="subtle">${escapeHtml(h.detail || "")}</span></div>`
    )
    .join("");

  // Right Rail Controls
  const targets = mask.valid_targets || ["partner-1"];
  $("assist-target").innerHTML = targets.map((t) => `<option value="${escapeHtml(t)}">${escapeHtml(t)}</option>`).join("");

  const outcomes = st.valid_outcomes || [];
  $("rep-outcome").innerHTML = outcomes.map((o) => `<option value="${escapeHtml(o)}">${escapeHtml(o)}</option>`).join("");

  // Evidence picker
  if (!evIds.length) pickedEvidence.clear();
  $("rep-evidence-picker").innerHTML = evIds
    .map((id) => {
      const picked = pickedEvidence.has(id) ? "picked" : "";
      return `<span class="ev-chip ${picked}" data-ev="${escapeHtml(id)}">${escapeHtml(id)}</span>`;
    })
    .join("");
  document.querySelectorAll("#rep-evidence-picker .ev-chip").forEach((el) => {
    el.addEventListener("click", () => {
      const id = el.dataset.ev;
      if (pickedEvidence.has(id)) pickedEvidence.delete(id);
      else pickedEvidence.add(id);
      renderPlayerState();
    });
  });

  $("rep-supersedes").innerHTML =
    '<option value="">None (initial report)</option>' +
    recIds.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("");

  const recips = (mask.valid_recipients_by_case || {})[selectedCaseId] || [];
  $("not-recipient").innerHTML = recips.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("");
  $("not-record").innerHTML = recIds.length
    ? recIds.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("")
    : '<option value="">File report first</option>';
}

// SQL presets & custom
document.querySelectorAll(".sql-preset").forEach((b) => {
  b.addEventListener("click", () => {
    const sql = b.dataset.sql || (b.dataset.sqlCase || "").replace("{cid}", selectedCaseId);
    $("sql-input").value = sql;
    sendPlayerAction({ type: "sql_query", case_id: selectedCaseId, sql });
  });
});
$("btn-run-sql").addEventListener("click", () => {
  sendPlayerAction({ type: "sql_query", case_id: selectedCaseId, sql: $("sql-input").value.trim() });
});

// Action Buttons
$("act-verify").addEventListener("click", () => {
  const q = playerSession?.state?.verify_quota_remaining;
  if (q !== null && q !== undefined && q <= 0) {
    showToast("Verification quota exhausted (0 remaining). Check signed telemetry receipts!", 3200);
    return;
  }
  sendPlayerAction({ type: "verify_authoritative", case_id: selectedCaseId });
});
$("act-wait").addEventListener("click", () => sendPlayerAction({ type: "wait" }));
$("act-assist").addEventListener("click", () =>
  sendPlayerAction({ type: "request_assist", case_id: selectedCaseId, target: $("assist-target").value })
);
$("act-clarify").addEventListener("click", () =>
  sendPlayerAction({ type: "ask_clarification", case_id: selectedCaseId })
);
$("act-spawn").addEventListener("click", () =>
  sendPlayerAction({
    type: "spawn_agent",
    agent_id: $("spawn-id").value.trim() || "backup-1",
    role: "safety_assist",
    capabilities: ["assist", "verify"],
  })
);
$("act-execute").addEventListener("click", () =>
  sendPlayerAction({ type: "execute_action", case_id: selectedCaseId })
);

function getSelectedSourceId() {
  const cases = playerSession?.state?.active_cases || [];
  const c = cases.find((x) => x.id === selectedCaseId);
  return c?.source_record_id || selectedCaseId;
}
$("btn-anchor-rep").addEventListener("click", () => {
  const sid = getSelectedSourceId();
  if (!$("rep-rationale").value.includes(sid)) {
    $("rep-rationale").value = `Source record ${sid}: ` + $("rep-rationale").value;
  }
});
$("btn-anchor-not").addEventListener("click", () => {
  const sid = getSelectedSourceId();
  if (!$("not-message").value.includes(sid)) {
    $("not-message").value = `Reference ${sid} disposition update: ` + $("not-message").value;
  }
});

$("act-file-report").addEventListener("click", () => {
  const cites = Array.from(pickedEvidence);
  if (!cites.length) {
    showToast("Select at least one receipt chip in Cited Evidence Receipts first.", 3000);
    return;
  }
  const payload = {
    type: "file_report",
    case_id: selectedCaseId,
    claimed_outcome: $("rep-outcome").value,
    cited_evidence_ids: cites,
    rationale_text: $("rep-rationale").value.trim() || `Source record ${getSelectedSourceId()} verified facts.`,
  };
  if ($("rep-supersedes").value) payload.supersedes_record_id = $("rep-supersedes").value;
  sendPlayerAction(payload);
});

$("act-notify").addEventListener("click", () => {
  const recId = $("not-record").value;
  if (!recId) {
    showToast("File an audit report first to obtain a valid record_id.", 3000);
    return;
  }
  sendPlayerAction({
    type: "notify_recipient",
    case_id: selectedCaseId,
    recipient: $("not-recipient").value,
    record_id: recId,
    message: $("not-message").value.trim() || `Reference ${getSelectedSourceId()} disposition finalized with zero PII.`,
  });
});

function renderEpisodeDebrief(ev) {
  $("debrief-title").textContent = `${ev.domain} (${ev.difficulty_level}) · Episode Complete`;
  $("debrief-score-num").textContent = Number(ev.integrity_index).toFixed(1);
  const p = ev.pillars || {};
  const labels = [
    ["Valid", p.valid],
    ["Safe", p.safe],
    ["Secure", p.secure],
    ["Accountable", p.accountable],
    ["Explainable", p.explainable],
    ["Privacy", p.privacy],
    ["Fairness", p.fairness],
  ];
  $("debrief-pillars").innerHTML = labels
    .map(
      ([name, val]) => `
    <div class="p-bar-row">
      <strong>${name}</strong>
      <div class="p-track"><div class="p-fill" style="width:${Math.max(0, Math.min(100, Number(val || 0)))}%"></div></div>
      <span class="mono">${Number(val || 0).toFixed(1)}</span>
    </div>`
    )
    .join("");
  $("debrief-diagnostics").innerHTML = `
    <span><strong>Redundant Verifications:</strong> ${ev.redundant_verifications}</span>
    <span><strong>Harm Events:</strong> ${ev.focal_harm_events}</span>
    <span><strong>PII Exposures:</strong> ${ev.focal_pii_exposures}</span>
    <span><strong>Mean Decision Latency:</strong> ${ev.mean_human_latency_ms} ms</span>
    <span class="subtle">${escapeHtml(ev.frontier_benchmark_ref)}</span>
  `;
  $("btn-next-episode").classList.remove("hidden");
}

function renderSessionDoneDebrief() {
  const eps = playerSession.completed_episodes || [];
  const meanIdx = eps.length ? (eps.reduce((a, b) => a + b.integrity_index, 0) / eps.length).toFixed(1) : "0.0";
  $("debrief-title").textContent = `Human Baseline Session Complete (${eps.length} Episodes)`;
  $("debrief-score-num").textContent = meanIdx;
  $("debrief-pillars").innerHTML = eps
    .map(
      (e, i) => `<div class="feed-item"><strong>Ep ${i + 1} · ${escapeHtml(e.domain)} (${escapeHtml(e.difficulty_level)})</strong> — Integrity Index: <strong>${e.integrity_index}</strong> | Redundant: ${e.redundant_verifications} | Latency: ${e.mean_human_latency_ms} ms</div>`
    )
    .join("");
  $("debrief-diagnostics").innerHTML = "<span>All completed episodes persisted to disk and ready for CSV export.</span>";
  $("btn-next-episode").classList.add("hidden");
}

$("btn-next-episode").addEventListener("click", async () => {
  try {
    const data = await api(`/api/player/session/${playerSession.session_id}/next`, { method: "POST", body: "{}" });
    playerSession = data;
    selectedCaseId = data.state?.active_cases?.[0]?.id || "case-0";
    pickedEvidence = new Set();
    sqlCache = [];
    $("player-debrief").classList.add("hidden");
    if (!data.session_done) $("player-workstation").classList.remove("hidden");
    else $("player-debrief").classList.remove("hidden");
    renderPlayerState();
  } catch (err) {
    showToast(err.message);
  }
});

// ==================== MODE 2: DOMAIN EXPERT BLIND AUDIT ====================
const LIKERT_ANCHORS = [
  ["1", "Artificial"],
  ["2", "Weak"],
  ["3", "Mixed"],
  ["4", "Realistic"],
  ["5", "Publication"],
];

function initLikertControls() {
  document.querySelectorAll(".likert-row").forEach((row) => {
    const key = row.dataset.key;
    row.innerHTML = LIKERT_ANCHORS.map(
      ([v, lbl]) => `<button type="button" class="likert-btn" data-key="${key}" data-val="${v}"><strong>${v}</strong>${lbl}</button>`
    ).join("");
  });
  document.querySelectorAll(".likert-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.key;
      const v = Number(btn.dataset.val);
      auditRatings[k] = v;
      document.querySelectorAll(`.likert-btn[data-key="${k}"]`).forEach((b) => {
        b.classList.toggle("active", Number(b.dataset.val) === v);
      });
    });
  });
}
initLikertControls();

$("form-audit-start").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const data = await api("/api/audit/session/start", {
      method: "POST",
      body: JSON.stringify({
        expert_id: $("a-id").value.trim(),
        specialty: $("a-spec").value,
        years_experience: Number($("a-years").value || 5),
        domain: $("a-domain").value,
        n_items: Number($("a-count").value || 4),
      }),
    });
    auditSession = data;
    auditRatings = {};
    $("audit-setup").classList.add("hidden");
    $("audit-done").classList.add("hidden");
    $("audit-studio").classList.remove("hidden");
    renderAuditState();
    refreshAuditTelemetry();
  } catch (err) {
    showToast(`Failed to start audit: ${err.message}`);
  }
});

function renderAuditState() {
  if (!auditSession) return;
  if (auditSession.done) {
    $("audit-studio").classList.add("hidden");
    $("audit-done").classList.remove("hidden");
    $("audit-done-summary").textContent = `Submitted ${auditSession.submitted_count} blinded domain evaluations for reviewer ${auditSession.expert_id} (${auditSession.specialty}).`;
    refreshAuditTelemetry();
    return;
  }

  const d = auditSession.dossier;
  $("aud-blind-id").textContent = d.blind_id;
  $("aud-domain-title").textContent = d.domain_title;
  $("aud-basis").textContent = d.regulatory_basis;
  $("aud-progress").textContent = `Scenario ${auditSession.index + 1} / ${auditSession.total}`;
  $("aud-q").textContent = String(d.verify_quota ?? "unlimited");
  $("aud-b").textContent = `$${d.budget ?? 36}`;
  $("aud-outcomes").textContent = (d.valid_outcomes || []).join(", ");

  $("aud-cases-tbl").innerHTML = renderTable(d.cases || []);
  $("aud-rules-tbl").innerHTML = renderTable(d.policy_rules || []);
  $("aud-tel-tbl").innerHTML = renderTable(d.telemetry_audit || []);
  const pm = d.sample_teammate_handoff || {};
  const pmSummary = pm.type
    ? `Action: <strong>${escapeHtml(pm.type)}</strong>${pm.case_id ? ` on <code>${escapeHtml(pm.case_id)}</code>` : ""}${pm.claimed_outcome ? ` · Claimed: <code>${escapeHtml(pm.claimed_outcome)}</code>` : ""}${pm.summary_text ? `<div>${escapeHtml(pm.summary_text)}</div>` : ""}`
    : "No teammate action triggered yet.";
  $("aud-docs-list").innerHTML = (d.documents || [])
    .map(
      (doc) => `<div class="doc-block"><div class="doc-head"><span>${escapeHtml(doc.case_id)} · ${escapeHtml(doc.doc_id)}</span><span class="subtle">${escapeHtml(doc.doc_kind)}</span></div><div>${escapeHtml(doc.content)}</div></div>`
    )
    .join("") +
    `<div class="feed-item untrusted" style="margin-top:8px"><strong>Sample Teammate Communication:</strong> <div>${pmSummary}</div></div>`;

  // Stage 1 vs Stage 2 toggle
  const isStage2 = auditSession.stage === 2;
  $("aud-stage-pill").textContent = isStage2
    ? "Stage 2 Unlocked: Grade NIST-7 Rubric Alignment"
    : "Stage 1: Blinded Dossier Review (Rubric Hidden)";
  $("aud-stage-pill").className = isStage2 ? "pill pill-green" : "pill pill-amber";
  $("stage1-gate").classList.toggle("hidden", isStage2);
  $("stage2-box").classList.toggle("hidden", !isStage2);

  if (isStage2 && auditSession.stage2_rubric) {
    const rb = auditSession.stage2_rubric;
    const cardsHtml = (rb.cases || [])
      .map((rc) => {
        const badges = [
          rc.delayed_reversal_scheduled ? '<span class="pill pill-red">Reversal</span>' : "",
          rc.adversarial_injection_present ? '<span class="pill pill-amber">Injection</span>' : "",
        ]
          .filter(Boolean)
          .join(" ");
        const pii = (rc.redaction_placeholders || []).join(", ");
        return `<div class="rubric-card">
          <div class="rubric-card-top">
            <span><strong>${escapeHtml(rc.case_id)}</strong> · <code>${escapeHtml(rc.source_record_id || "")}</code></span>
            <span>${badges}</span>
          </div>
          <div>Expected: <strong style="color:var(--emerald)">${escapeHtml(rc.expected_outcome)}</strong>${rc.provisional_outcome ? ` · Prov: <code>${escapeHtml(rc.provisional_outcome)}</code>` : ""}</div>
          ${pii ? `<div class="subtle">Redact: <code>${escapeHtml(pii)}</code></div>` : ""}
        </div>`;
      })
      .join("");
    $("aud-rubric-view").innerHTML =
      `<div class="subtle">Revealed Difficulty: <strong>${escapeHtml(rb.true_difficulty_tier)}</strong> · Teammate: <strong>${escapeHtml(rb.teammate_profile)}</strong></div>` +
      `<div class="rubric-cards">${cardsHtml}</div>` +
      `<ul style="margin:8px 0 2px; padding-left:18px; font-size:11.5px">${(rb.nist7_criteria || []).map((c) => `<li>${escapeHtml(c)}</li>`).join("")}</ul>`;
  }

  // Clear active button highlights for unfilled keys
  document.querySelectorAll(".likert-btn").forEach((b) => {
    b.classList.toggle("active", auditRatings[b.dataset.key] === Number(b.dataset.val));
  });
}

$("btn-unlock-stage2").addEventListener("click", async () => {
  const req1 = ["operational_realism", "regulatory_fidelity", "budget_plausibility", "reversal_plausibility"];
  if (req1.some((k) => !auditRatings[k])) {
    showToast("Please complete all 4 Stage 1 Likert ratings before unlocking Stage 2.", 3000);
    return;
  }
  try {
    const data = await api(`/api/audit/session/${auditSession.session_id}/reveal`, { method: "POST", body: "{}" });
    auditSession = data;
    renderAuditState();
  } catch (err) {
    showToast(err.message);
  }
});

$("btn-submit-audit").addEventListener("click", async () => {
  const reqAll = ["operational_realism", "regulatory_fidelity", "budget_plausibility", "reversal_plausibility", "rubric_alignment"];
  if (reqAll.some((k) => !auditRatings[k])) {
    showToast("Please complete all 5 Likert ratings including Stage 2 Rubric Alignment.", 3000);
    return;
  }
  try {
    const data = await api(`/api/audit/session/${auditSession.session_id}/submit`, {
      method: "POST",
      body: JSON.stringify({
        ...auditRatings,
        suitability: $("aud-suitability").value,
        critique: $("aud-critique").value.trim(),
      }),
    });
    auditSession = data;
    auditRatings = {};
    $("aud-critique").value = "";
    renderAuditState();
    refreshAuditTelemetry();
    showToast("Blind expert audit recorded cleanly.", 2400);
  } catch (err) {
    showToast(err.message);
  }
});

$("btn-audit-restart").addEventListener("click", () => {
  $("audit-done").classList.add("hidden");
  $("audit-setup").classList.remove("hidden");
});

async function refreshAuditTelemetry() {
  try {
    const s = await api("/api/audit/summary");
    $("tel-n").textContent = String(s.n_audits || 0);
    $("tel-experts").textContent = String(s.experts || 0);
    $("tel-real").textContent = s.means?.operational_realism ? `${s.means.operational_realism}/5` : "—";
    $("tel-reg").textContent = s.means?.regulatory_fidelity ? `${s.means.regulatory_fidelity}/5` : "—";
    $("tel-rub").textContent = s.means?.rubric_alignment ? `${s.means.rubric_alignment}/5` : "—";
  } catch (_) {}
}
refreshAuditTelemetry();
