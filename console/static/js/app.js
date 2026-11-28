const NAV = [
  ["overview", "#/", "Overview", iconGrid],
  ["projects", "#/projects", "Projects", iconFolder],
  ["queue", "#/queue", "Work queue", iconList],
  ["dispatches", "#/dispatches", "Dispatches", iconSend],
  ["agents", "#/agents", "Agents", iconPeople],
  ["activity", "#/activity", "Activity", iconPulse],
];

const TASK_ORDER = ["PENDING", "IN_PROGRESS", "BLOCKED", "IMPLEMENTED", "VERIFIED", "ACCEPTED"];

const nav = document.querySelector("#nav");
const view = document.querySelector("#view");
const title = document.querySelector("#page-title");
const eyebrow = document.querySelector("#eyebrow");

document.querySelector("#reload").addEventListener("click", () => render());
window.addEventListener("hashchange", () => render());

function iconGrid() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.4" d="M2 2h5v5H2zM9 2h5v5H9zM2 9h5v5H2zM9 9h5v5H9z"/></svg>';
}
function iconFolder() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.4" d="M2 4h4l1.2 1.5H14V13H2z"/></svg>';
}
function iconList() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.4" d="M5 3h9M5 8h9M5 13h9M2.5 3h0M2.5 8h0M2.5 13h0"/></svg>';
}
function iconSend() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.4" d="M2 8h12M10 4l4 4-4 4"/></svg>';
}
function iconPeople() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="6" cy="5" r="2" fill="none" stroke="currentColor"/><path fill="none" stroke="currentColor" stroke-width="1.4" d="M2.5 13c.4-2 1.8-3 3.5-3s3.1 1 3.5 3M11 5.2a1.7 1.7 0 0 1 0 3.2M11 10c1.4.2 2.4 1.1 2.8 3"/></svg>';
}
function iconPulse() {
  return '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.4" d="M1 9h3l2-4 3 8 2-4h4"/></svg>';
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#39;",
  }[ch]));
}

function route() {
  const hash = location.hash || "#/";
  const project = hash.match(/^#\/projects\/([^/]+)$/);
  if (project) return { name: "project", id: decodeURIComponent(project[1]) };
  const known = {
    "#/": "overview",
    "#/projects": "projects",
    "#/queue": "queue",
    "#/dispatches": "dispatches",
    "#/agents": "agents",
    "#/activity": "activity",
  };
  return { name: known[hash] || "missing" };
}

function paintNav(current) {
  nav.innerHTML = NAV.map(([id, href, label, icon]) => {
    const currentAttr = current === id ? ' aria-current="page"' : "";
    return `<a href="${href}"${currentAttr}>${icon()}<span>${label}</span></a>`;
  }).join("");
}

async function api(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  const payload = await response.json();
  if (!response.ok) {
    const message = payload && payload.error && payload.error.message
      ? payload.error.message
      : "The console could not read that record.";
    const error = new Error(message);
    error.code = payload && payload.error ? payload.error.code : "read-failed";
    throw error;
  }
  return payload;
}

function statusChip(status) {
  const known = status && /^[A-Za-z0-9_-]{1,40}$/.test(status) ? status : "unknown";
  const label = status ? esc(status) : "unrecorded";
  return `<span class="status ${esc(known)}"><i></i>${label}</span>`;
}

function countChips(counts) {
  const entries = Object.entries(counts || {}).filter(([, count]) => count);
  if (!entries.length) return '<span class="quiet">No structured records</span>';
  return entries.map(([status, count]) => `${statusChip(status)} <span class="quiet">${esc(count)}</span>`).join(" ");
}

function metric(label, value, note) {
  return `<article class="metric"><span>${esc(label)}</span><strong>${esc(value)}</strong><span>${esc(note)}</span></article>`;
}

function empty(heading, copy) {
  return `<section class="empty"><h2>${esc(heading)}</h2><p>${esc(copy)}</p></section>`;
}

function banner(message) {
  return `<section class="banner error" role="alert"><p>${esc(message)}</p></section>`;
}

function setPage(section, heading) {
  eyebrow.textContent = section;
  title.textContent = heading;
  document.title = `${heading} · Organization Console`;
}

async function render() {
  const current = route();
  paintNav(current.name === "project" ? "projects" : current.name);
  view.innerHTML = '<section class="empty"><h2>Reading records</h2><p>The console is reading this repository. Counts stay blank until that read finishes.</p></section>';
  try {
    if (current.name === "overview") await renderOverview();
    else if (current.name === "projects") await renderProjects();
    else if (current.name === "project") await renderProject(current.id);
    else if (current.name === "agents") await renderAgents();
    else if (current.name === "queue") await renderQueue();
    else if (current.name === "dispatches") await renderDispatches();
    else if (current.name === "activity") await renderActivity();
    else {
      setPage("Console", "Not found");
      view.innerHTML = empty("That view is not in the console", "Use the navigation to open a recorded view.");
    }
  } catch (error) {
    setPage("Console", "Could not read records");
    view.innerHTML = banner(error.message || "The console could not read the repository.");
  }
  view.focus();
}

async function renderOverview() {
  const org = await api("/api/organization");
  setPage("Organization", org.name || "Name not recorded");
  const activity = org.recentActivity || [];
  view.innerHTML = `
    <p class="lead">${esc(org.description || "No description was found in README.md.")}</p>
    <section class="metrics">
      ${metric("Projects", org.projectCount, "Discovered from projects/")}
      ${metric("Configured agents", org.configuredAgentCount, "Definition files only")}
      ${metric("Running agents", "Unknown", "No live process record")}
      ${metric("Structured tasks", org.taskTotal, "JSON control records")}
    </section>
    <div class="layout">
      <section class="panel">
        <p class="section-label">Task status</p>
        ${org.taskTotal ? `<div class="chips">${TASK_ORDER.map((status) => `${statusChip(status)} <span class="quiet">${esc(org.taskCounts[status] || 0)}</span>`).join(" ")}</div>` : empty("No task records", "No JSON files were found under control/tasks. Markdown task lists are not counted.")}
        <p class="section-label" style="margin-top:18px">Dispatch status</p>
        ${org.dispatchTotal ? `<div class="chips">${countChips(org.dispatchCounts)}</div>` : empty("No dispatch packets", "Prepared, invoked, and completed counts stay at zero until a packet file exists.")}
      </section>
      <section class="panel">
        <p class="section-label">Recent activity</p>
        ${activity.length ? activityList(activity) : empty("No recorded activity", org.activityNote || "No dated work-log heading or task transition was found.")}
      </section>
    </div>
    <section style="margin-top:14px">
      <p class="section-label">Projects</p>
      ${projectCards(org.projects)}
    </section>
  `;
}

function projectCards(projects) {
  if (!projects || !projects.length) {
    return empty("No projects discovered", "A project directory needs PROJECT_STATE.md, CLIENT_BRIEF.md, or control/policy.json. Template directories are skipped.");
  }
  return `<div class="project-grid">${projects.map((project) => `
    <article class="card">
      <p class="meta-label">${esc(project.id)}</p>
      <h2>${esc(project.name)}</h2>
      <p>${esc(project.stateExcerpt || project.description || "No prose description was recorded.")}</p>
      <p class="quiet">${esc(project.stateExcerpt ? "From PROJECT_STATE.md" : (project.descriptionSource ? `From ${project.descriptionSource}` : "No description source"))}</p>
      <div class="chips">${statusLine(project.phase, project.lastUpdated)}</div>
      <div class="chips">${countChips(project.taskCounts)}</div>
      <a class="text-link" href="#/projects/${encodeURIComponent(project.id)}">Open project</a>
    </article>
  `).join("")}</div>`;
}

function statusLine(phase, updated) {
  const bits = [];
  bits.push(`<span class="chip">${esc(phase || "Phase not recorded")}</span>`);
  bits.push(`<span class="chip">${esc(updated || "Update time not recorded")}</span>`);
  return bits.join("");
}

function activityList(events) {
  return `<ol class="activity">${events.map((event) => `
    <li>
      <div><time>${esc(event.at || "No date")}</time><div class="source-tag">${esc(event.source)}</div></div>
      <div>
        <strong>${esc(event.title || "Untitled recorded event")}</strong>
        <div class="quiet">${esc(event.projectId || "")}${event.detail ? ` · ${esc(event.detail)}` : ""}</div>
      </div>
    </li>
  `).join("")}</ol>`;
}

async function renderProjects() {
  const payload = await api("/api/projects");
  setPage("Repository", "Projects");
  view.innerHTML = `<p class="lead">${esc(payload.discovery)}</p>${projectCards(payload.projects)}`;
}

async function renderProject(id) {
  let payload;
  try {
    payload = await api(`/api/projects/${encodeURIComponent(id)}`);
  } catch (error) {
    setPage("Project", "Project unavailable");
    view.innerHTML = banner(error.message);
    return;
  }
  const project = payload.project;
  setPage(project.id, project.name || project.id);
  const tasks = payload.tasks.tasks || [];
  const dispatches = payload.dispatches.dispatches || [];
  const lead = project.stateExcerpt || project.description || "No prose description was recorded.";
  const leadSource = project.stateExcerpt ? "PROJECT_STATE.md" : (project.descriptionSource || "");
  view.innerHTML = `
    <p class="lead">${esc(lead)} ${leadSource ? `Source: ${esc(leadSource)}.` : ""}</p>
    ${project.description && project.stateExcerpt ? `<p class="quiet">README.md says: ${esc(project.description)}</p>` : ""}
    <div class="split">
      <section class="panel">
        <p class="section-label">Current state</p>
        ${payload.state.available ? `<dl class="definition">
          <dt>Phase</dt><dd>${esc(payload.state.phase || "Not recorded in the expected field")}</dd>
          <dt>Updated</dt><dd>${esc(payload.state.lastUpdated || "Not recorded")}</dd>
          <dt>Source</dt><dd>${esc(payload.state.source || "Unavailable")}</dd>
        </dl><p class="quiet" style="margin-top:12px">${esc(payload.state.excerpt || "No verified-summary paragraph was found.")}</p>` : empty("State file missing or unlabeled", "Phase is shown only when PROJECT_STATE.md contains the labeled field.")}
      </section>
      <section class="panel">
        <p class="section-label">Requirements</p>
        ${payload.requirements.present ? `<p>${esc(payload.requirements.heading || "Requirements file is present.")}</p><p class="quiet">Source: ${esc(payload.requirements.source)}. The file is context, not an execution record.</p>` : empty("Requirements file not available", payload.requirements.problem || "REQUIREMENTS.md was not read.")}
        <p class="quiet" style="margin-top:12px">${payload.markdownTaskRegisterPresent ? "A markdown task register exists. It is not listed here as execution status." : "No markdown task register was found."}</p>
      </section>
    </div>
    <section class="stack" style="margin-top:14px">
      <section class="panel">
        <p class="section-label">Tasks from control records</p>
        ${taskTable(tasks, false)}
      </section>
      <section class="panel">
        <p class="section-label">Dispatch history</p>
        <p class="quiet">${esc(payload.dispatches.note || "")}</p>
        ${dispatchTable(dispatches)}
      </section>
      <section class="panel">
        <p class="section-label">Risks and blockers</p>
        ${riskTable(payload.risks)}
      </section>
      <section class="panel">
        <p class="section-label">Project activity</p>
        ${(payload.activity.events || []).length ? activityList(payload.activity.events) : empty("No dated project activity", payload.activity.note || "")}
      </section>
    </section>
  `;
}

function taskTable(tasks, showProject) {
  if (!tasks.length) {
    return empty("No structured tasks", "This view lists JSON files in control/tasks only.");
  }
  return `<div class="table-wrap"><table>
    <thead><tr>${showProject ? "<th>Project</th>" : ""}<th>Task</th><th>Objective</th><th>Role</th><th>Dependencies</th><th>Status</th><th>Blocker</th><th>Contract</th></tr></thead>
    <tbody>${tasks.map((task) => `<tr>
      ${showProject ? `<td class="mono">${esc(task.projectId || "")}</td>` : ""}
      <td class="mono">${esc(task.taskId)}</td>
      <td>${esc(task.objective || "Objective not recorded")}</td>
      <td>${esc(task.owner || "Unassigned")}</td>
      <td class="mono">${esc((task.dependsOn || []).join(", ") || "None")}</td>
      <td>${statusChip(task.status)}</td>
      <td>${esc(task.blocker || "None recorded")}</td>
      <td class="mono">${task.contractVersion == null ? "Not recorded" : esc(task.contractVersion)}</td>
    </tr>`).join("")}</tbody>
  </table></div>`;
}

function dispatchTable(rows) {
  if (!rows.length) {
    return empty("No dispatch packets", "A packet is created by prepare. It does not mean an agent was invoked.");
  }
  return `<div class="table-wrap"><table>
    <thead><tr><th>Dispatch</th><th>Task</th><th>Role</th><th>Invocation</th><th>Status</th><th>Contract</th><th>Result</th></tr></thead>
    <tbody>${rows.map((row) => `<tr>
      <td class="mono">${esc(row.dispatchId)}</td>
      <td class="mono">${esc(row.taskId || "Not recorded")}</td>
      <td>${esc(row.agentRole || "Not recorded")}</td>
      <td class="mono">${esc(row.invocationId || "Not recorded")}</td>
      <td>${statusChip(row.dispatchStatus)}</td>
      <td class="mono">${row.contractVersion == null ? "Not recorded" : esc(row.contractVersion)}</td>
      <td>${esc(displayValue(row.result) || displayValue(row.evidence) || "No result recorded")}</td>
    </tr>`).join("")}</tbody>
  </table></div>`;
}

function displayValue(value) {
  if (value == null || value === "") return "";
  if (typeof value === "string") return value;
  try { return JSON.stringify(value); } catch (_error) { return ""; }
}

function riskTable(payload) {
  const risks = payload.risks || [];
  if (!risks.length) {
    return empty("No parsed risk table", payload.parse === "absent" ? "RISKS_AND_ISSUES.md was not found." : "The risk file was present but its table could not be parsed. Nothing was invented.");
  }
  const headers = Object.keys(risks[0]);
  return `<div class="table-wrap"><table>
    <thead><tr>${headers.map((header) => `<th>${esc(header)}</th>`).join("")}</tr></thead>
    <tbody>${risks.map((risk) => `<tr>${headers.map((header) => `<td>${esc(risk[header])}</td>`).join("")}</tr>`).join("")}</tbody>
  </table></div>`;
}

async function renderAgents() {
  const payload = await api("/api/agents");
  setPage("Organization", "Agents");
  const agents = payload.agents || [];
  view.innerHTML = `
    <p class="lead">${esc(payload.note)}</p>
    <section class="metrics">
      ${metric("Configured", payload.configuredCount, "Files in .cursor/agents")}
      ${metric("Runtime", "Unknown", "Not treated as online")}
    </section>
    ${agents.length ? `<div class="agent-grid">${agents.map((agent) => `
      <article class="card">
        <p class="meta-label">${esc(agent.id)}</p>
        <h2>${esc(agent.name)}</h2>
        <p>${esc(agent.role || "Role heading not recorded")}</p>
        <p>${esc(agent.description || "No description in the definition file.")}</p>
        <div class="chips">${statusChip("Configured")}<span class="chip">Runtime ${esc(agent.runtimeStatus || "Unknown")}</span></div>
      </article>
    `).join("")}</div>` : empty("No agent definitions", "No Markdown files were found in .cursor/agents.")}
  `;
}

async function renderQueue() {
  const projects = await api("/api/projects");
  const groups = await Promise.all((projects.projects || []).map(async (project) => {
    const payload = await api(`/api/projects/${encodeURIComponent(project.id)}/tasks`);
    return payload.tasks.map((task) => ({ ...task, projectId: project.id }));
  }));
  const tasks = groups.flat();
  setPage("Execution", "Work queue");
  view.innerHTML = `<p class="lead">Statuses come from control/tasks JSON. A markdown register is not a task in this queue.</p>${taskTable(tasks, true)}`;
}

async function renderDispatches() {
  const projects = await api("/api/projects");
  const groups = await Promise.all((projects.projects || []).map(async (project) => {
    const payload = await api(`/api/projects/${encodeURIComponent(project.id)}/dispatches`);
    return { projectId: project.id, ...payload };
  }));
  const rows = groups.flatMap((group) => group.dispatches.map((row) => ({ ...row, projectId: group.projectId })));
  const lines = groups.flatMap((group) => (group.unlinkedInvocationLines || []).map((line) => ({ ...line, projectId: group.projectId })));
  setPage("Execution", "Dispatches");
  view.innerHTML = `
    <p class="lead">Prepared means a packet was stored. An invocation id means one was recorded. Neither status means the task is verified.</p>
    ${rows.length ? `<div class="table-wrap"><table>
      <thead><tr><th>Project</th><th>Dispatch</th><th>Task</th><th>Role</th><th>Invocation</th><th>Status</th><th>Contract</th><th>Result / evidence</th></tr></thead>
      <tbody>${rows.map((row) => `<tr>
        <td class="mono">${esc(row.projectId)}</td>
        <td class="mono">${esc(row.dispatchId)}</td>
        <td class="mono">${esc(row.taskId || "Not recorded")}</td>
        <td>${esc(row.agentRole || "Not recorded")}</td>
        <td class="mono">${esc(row.invocationId || "Not recorded")}</td>
        <td>${statusChip(row.dispatchStatus)}</td>
        <td class="mono">${row.contractVersion == null ? "Not recorded" : esc(row.contractVersion)}</td>
        <td>${esc(displayValue(row.result) || displayValue(row.evidence) || "No result recorded")}</td>
      </tr>`).join("")}</tbody>
    </table></div>` : empty("No dispatch packets", "No packet files were found. Invocation lines without a packet are listed separately when they exist.")}
    <section class="panel" style="margin-top:14px">
      <p class="section-label">Invocation lines not linked to a packet</p>
      ${lines.length ? `<div class="table-wrap"><table>
        <thead><tr><th>Project</th><th>Task</th><th>Invoked</th><th>Invocation</th><th>Outcome</th><th>At</th></tr></thead>
        <tbody>${lines.map((line) => `<tr>
          <td class="mono">${esc(line.projectId)}</td>
          <td class="mono">${esc(line.taskId || "Not recorded")}</td>
          <td>${line.invoked === true ? "true" : line.invoked === false ? "false" : "Not recorded"}</td>
          <td class="mono">${esc(line.invocationId || "Not recorded")}</td>
          <td>${esc(line.outcome || "Not recorded")}</td>
          <td class="mono">${esc(line.at || "Not recorded")}</td>
        </tr>`).join("")}</tbody>
      </table></div>` : empty("No unlinked invocation lines", "A jsonl line is shown here only when its invocation id does not match a packet.")}
    </section>
  `;
}

async function renderActivity() {
  const payload = await api("/api/activity");
  setPage("Records", "Activity");
  view.innerHTML = `
    <p class="lead">${esc(payload.note)}</p>
    ${(payload.events || []).length ? activityList(payload.events) : empty("No dated events", "Work-log headings need a YYYY-MM-DD prefix. Other prose is not turned into events.")}
    ${(payload.undated || []).length ? `<section class="panel" style="margin-top:14px"><p class="section-label">Records without a sortable time</p>${activityList(payload.undated)}</section>` : ""}
  `;
}

render();
